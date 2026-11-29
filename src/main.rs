mod db;
mod routing;
mod simulator;

use clap::{Parser, Subcommand};
use dotenvy::dotenv;

#[derive(Parser)]
#[command(
    name = "smart-waste",
    about = "CLI Smart Waste - Gestion IA/IoT des déchets"
)]
struct Cli {
    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand)]
enum Commands {
    /// Initialise les conteneurs de test dans MariaDB
    InitData,
    /// Génère des mesures simulées de balances IoT
    Simulate {
        #[arg(short, long, default_value_t = 5)]
        count: u32,
    },
    /// Affiche l'état actuel des conteneurs (Vue Admin)
    Status,
    /// Calcule le trajet optimal pour les conteneurs pleins
    Route {
        #[arg(short, long, default_value_t = 70.0)]
        threshold: f64,
    },
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    dotenv().ok();
    let cli = Cli::parse();
    let pool = db::connect_db().await?;

    match cli.command {
        Commands::InitData => simulator::seed_containers(&pool).await?,
        Commands::Simulate { count } => simulator::simulate_measurements(&pool, count).await?,
        Commands::Status => {
            let statuses = db::get_containers_status(&pool).await?;
            println!(
                "{:<10} | {:<18} | {:<8} | {:<10}",
                "ID", "Quartier", "Priorité", "Remplissage"
            );
            println!("{:-<55}", "");
            for s in statuses {
                let fill = s
                    .fill_percentage
                    .map_or("N/A".to_string(), |v| format!("{:.1}%", v));
                println!(
                    "{:<10} | {:<18} | {:<8} | {:<10}",
                    s.id,
                    s.district,
                    s.priority_level.unwrap_or(1),
                    fill
                );
            }
        }
        Commands::Route { threshold } => {
            let rows: Vec<(String, String, f64, f64, f64)> = sqlx::query_as(
                r#"
                SELECT c.id, c.district, c.latitude, c.longitude, m.fill_percentage
                FROM containers c
                JOIN measurements m ON c.id = m.container_id
                WHERE m.id IN (
                    SELECT MAX(id) FROM measurements GROUP BY container_id
                )
                AND m.fill_percentage >= ?
                "#,
            )
            .bind(threshold)
            .fetch_all(&pool)
            .await?;

            if rows.is_empty() {
                println!(
                    "Aucun conteneur au-dessus de {:.1}% de remplissage.",
                    threshold
                );
            } else {
                let stops: Vec<routing::Stop> = rows
                    .into_iter()
                    .map(|(id, district, lat, lon, fill_percentage)| routing::Stop {
                        id,
                        district,
                        lat,
                        lon,
                        fill_percentage,
                    })
                    .collect();

                // Point de départ : dépôt (coordonnées exemple)
                let (route, total_km) = routing::optimize_route(48.8566, 2.3522, stops);

                println!("=== Trajet optimal (seuil >= {:.1}%) ===", threshold);
                for (i, stop) in route.iter().enumerate() {
                    println!(
                        "{}. {} ({}) - Remplissage : {:.1}%",
                        i + 1,
                        stop.id,
                        stop.district,
                        stop.fill_percentage
                    );
                }
                println!("Distance totale estimée : {:.2} km", total_km);
            }
        }
    }
    Ok(())
}
