use rand::Rng;
use sqlx::MySqlPool;

pub async fn seed_containers(pool: &MySqlPool) -> Result<(), sqlx::Error> {
    let containers = vec![
        ("CONT-001", "Centre-Ville", 48.8566, 2.3522, 100.0, 3),
        ("CONT-002", "Centre-Ville", 48.8570, 2.3530, 100.0, 3),
        ("CONT-003", "Quartier Nord", 48.8700, 2.3500, 150.0, 1),
        ("CONT-004", "Zone Industrielle", 48.8400, 2.3700, 200.0, 2),
    ];

    for (id, district, lat, lon, cap, prio) in containers {
        sqlx::query(
            "INSERT IGNORE INTO containers (id, district, latitude, longitude, max_capacity_kg, priority_level)
             VALUES (?, ?, ?, ?, ?, ?)"
        )
        .bind(id).bind(district).bind(lat).bind(lon).bind(cap).bind(prio)
        .execute(pool)
        .await?;
    }
    println!("Conteneurs de test initialisés.");
    Ok(())
}

pub async fn simulate_measurements(pool: &MySqlPool, count: u32) -> Result<(), sqlx::Error> {
    let ids: Vec<(String, f32)> = sqlx::query_as("SELECT id, max_capacity_kg FROM containers")
        .fetch_all(pool)
        .await?;

    let mut rng = rand::thread_rng();

    for _ in 0..count {
        for (id, max_cap) in &ids {
            let fill_pct: f32 = rng.gen_range(10.0..=100.0);
            let weight_kg = (fill_pct / 100.0) * max_cap;

            sqlx::query(
                "INSERT INTO measurements (container_id, weight_kg, fill_percentage) VALUES (?, ?, ?)"
            )
            .bind(id).bind(weight_kg).bind(fill_pct)
            .execute(pool)
            .await?;
        }
    }
    println!("{} séries de mesures simulées insérées.", count);
    Ok(())
}
