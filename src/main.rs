mod api;
mod auth;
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
    /// Simule la collecte d'un conteneur par un camion (chute de poids à 0)
    Collect {
        #[arg(long)]
        container: String,
        #[arg(long, default_value = "CAMION-01")]
        truck: String,
    },
    /// Lancer le serveur API REST pour le frontend React
    Serve {
        #[arg(short, long, default_value_t = 8080)]
        port: u16,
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
        Commands::Collect { container, truck } => {
            // 1. Récupérer le dernier poids connu du conteneur
            let last_weight: Option<(f32,)> = sqlx::query_as(
                "SELECT weight_kg FROM measurements WHERE container_id = ? ORDER BY measured_at DESC LIMIT 1",
            )
            .bind(&container)
            .fetch_optional(&pool)
            .await?;

            let previous_weight = match last_weight {
                Some((w,)) if w > 0.0 => w,
                Some(_) => {
                    println!("Le conteneur {} est déjà vide (0.0 kg).", container);
                    return Ok(());
                }
                None => {
                    println!("Aucune mesure trouvée pour le conteneur {}.", container);
                    return Ok(());
                }
            };

            // 2. Simuler la chute brutale de poids (remise à 0%)
            sqlx::query(
                "INSERT INTO measurements (container_id, weight_kg, fill_percentage) VALUES (?, 0.0, 0.0)",
            )
            .bind(&container)
            .execute(&pool)
            .await?;

            // 3. Enregistrer la collecte dans l'historique
            sqlx::query(
                "INSERT INTO collections (container_id, truck_id, collected_weight_kg) VALUES (?, ?, ?)",
            )
            .bind(&container)
            .bind(&truck)
            .bind(previous_weight)
            .execute(&pool)
            .await?;

            println!(
                "Collecte détectée ! Conteneur {} vidé par {} (-{:.1} kg -> 0.0%).",
                container, truck, previous_weight
            );
        }
        Commands::Serve { port } => {
            api::start_server(pool, port).await?;
        }
    }
    Ok(())
}
