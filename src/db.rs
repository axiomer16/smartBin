use sqlx::{mysql::MySqlPoolOptions, MySqlPool, FromRow};
use std::env;

#[derive(Debug, FromRow)]
pub struct ContainerStatus {
    pub id: String,
    pub district: String,
    pub priority_level: Option<i32>,
    pub fill_percentage: Option<f32>,
}

pub async fn connect_db() -> Result<MySqlPool, sqlx::Error> {
    let database_url = env::var("DATABASE_URL")
        .expect("DATABASE_URL doit être défini dans le fichier .env");
    MySqlPoolOptions::new()
        .max_connections(5)
        .connect(&database_url)
        .await
}

pub async fn get_containers_status(pool: &MySqlPool) -> Result<Vec<ContainerStatus>, sqlx::Error> {
    sqlx::query_as::<_, ContainerStatus>(
        r#"
        SELECT c.id, c.district, c.priority_level,
               (SELECT m.fill_percentage FROM measurements m
                WHERE m.container_id = c.id
                ORDER BY m.measured_at DESC LIMIT 1) as fill_percentage
        FROM containers c
        "#
    )
    .fetch_all(pool)
    .await
}
