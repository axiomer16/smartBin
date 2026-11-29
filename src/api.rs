use axum::{routing::get, Json, Router};
use serde_json::{json, Value};
use sqlx::MySqlPool;
use std::net::SocketAddr;
use tower_http::cors::CorsLayer;

pub async fn start_server(pool: MySqlPool, port: u16) -> Result<(), Box<dyn std::error::Error>> {
    let app = Router::new()
        .route("/api/health", get(health_check))
        .layer(CorsLayer::permissive())
        .with_state(pool);

    let addr = SocketAddr::from(([0, 0, 0, 0], port));
    println!("API Smart Waste démarrée sur http://localhost:{}", port);

    let listener = tokio::net::TcpListener::bind(addr).await?;
    axum::serve(listener, app).await?;

    Ok(())
}

async fn health_check() -> Json<Value> {
    Json(json!({
        "status": "ok",
        "service": "smart-waste-api"
    }))
}
