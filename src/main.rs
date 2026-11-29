mod db;
mod simulator;

use clap::{Parser, Subcommand};
use dotenvy::dotenv;

#[derive(Parser)]
#[command(name = "smart-waste", about = "CLI Smart Waste - Gestion IA/IoT des déchets")]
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
            println!("{:<10} | {:<18} | {:<8} | {:<10}", "ID", "Quartier", "Priorité", "Remplissage");
            println!("{:-<55}", "");
            for s in statuses {
                let fill = s.fill_percentage.map_or("N/A".to_string(), |v| format!("{:.1}%", v));
                println!("{:<10} | {:<18} | {:<8} | {:<10}", s.id, s.district, s.priority_level.unwrap_or(1), fill);
            }
        }
    }
    Ok(())
}
