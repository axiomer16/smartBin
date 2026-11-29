use crate::auth::AuthUser;
use axum::{
    extract::{Query, State},
    http::StatusCode,
    routing::{get, post},
    Json, Router,
};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sqlx::{MySqlPool, Row};
use std::net::SocketAddr;
use tower_http::cors::CorsLayer;

use crate::routing::{self, Stop};

pub async fn start_server(pool: MySqlPool, port: u16) -> Result<(), Box<dyn std::error::Error>> {
    crate::auth::seed_default_users(&pool)
        .await
        .expect("Erreur lors de l'initialisation des utilisateurs");

    let app = Router::new()
        .route("/api/health", get(health_check))
        .route("/api/containers", get(get_containers))
        .route("/api/route", get(get_route))
        .route("/api/collect", post(post_collect))
        .route("/api/history", get(get_history))
        .route("/api/login", post(crate::auth::login))
        .route("/api/notifications", get(get_notifications))
        .layer(CorsLayer::permissive())
        .with_state(pool);

    let addr = SocketAddr::from(([0, 0, 0, 0], port));
    println!("API Smart Waste démarrée sur http://localhost:{}", port);

    let listener = tokio::net::TcpListener::bind(addr).await?;
    axum::serve(listener, app).await?;

    Ok(())
}

async fn health_check() -> Json<Value> {
    Json(json!({ "status": "ok", "service": "smart-waste-api" }))
}

// --- 1. GET /api/containers ---
#[derive(Serialize)]
struct ContainerStatus {
    id: String,
    district: String,
    priority: i32,
    latitude: f64,
    longitude: f64,
    fill_percentage: f64,
}

async fn get_containers(
    AuthUser(claims): AuthUser,
    State(pool): State<MySqlPool>,
) -> Result<Json<Vec<ContainerStatus>>, (StatusCode, String)> {
    if claims.role != "admin" {
        return Err((
            StatusCode::FORBIDDEN,
            "Accès réservé aux administrateurs".to_string(),
        ));
    }
    let rows = sqlx::query(
        r#"
        SELECT c.id, c.district, c.priority_level AS priority,
               CAST(c.latitude AS DOUBLE) AS latitude,
               CAST(c.longitude AS DOUBLE) AS longitude,
               COALESCE(CAST(m.fill_percentage AS DOUBLE), 0.0) AS fill_percentage
        FROM containers c
        LEFT JOIN measurements m ON m.id = (
            SELECT id FROM measurements
            WHERE container_id = c.id
            ORDER BY measured_at DESC, id DESC
            LIMIT 1
        )
        ORDER BY c.id
        "#,
    )
    .fetch_all(&pool)
    .await
    .map_err(|e| (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()))?;

    let result = rows
        .into_iter()
        .map(|r| ContainerStatus {
            id: r.get("id"),
            district: r.get("district"),
            priority: r.get("priority"),
            latitude: r.get("latitude"),
            longitude: r.get("longitude"),
            fill_percentage: r.get("fill_percentage"),
        })
        .collect();

    Ok(Json(result))
}

// --- 2. GET /api/route?threshold=70 ---
#[derive(Deserialize)]
struct RouteQuery {
    threshold: Option<f64>,
}

async fn get_route(
    AuthUser(_claims): AuthUser,
    State(pool): State<MySqlPool>,
    Query(params): Query<RouteQuery>,
) -> Result<Json<Value>, (StatusCode, String)> {
    let threshold = params.threshold.unwrap_or(70.0);

    let rows = sqlx::query(
        r#"
        SELECT c.id, c.district,
               CAST(c.latitude AS DOUBLE) AS latitude,
               CAST(c.longitude AS DOUBLE) AS longitude,
               CAST(m.fill_percentage AS DOUBLE) AS fill_percentage
        FROM containers c
        JOIN measurements m ON m.id = (
            SELECT id FROM measurements
            WHERE container_id = c.id
            ORDER BY measured_at DESC, id DESC
            LIMIT 1
        )
        WHERE m.fill_percentage >= ?
        "#,
    )
    .bind(threshold)
    .fetch_all(&pool)
    .await
    .map_err(|e| (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()))?;

    let stops: Vec<Stop> = rows
        .into_iter()
        .map(|r| Stop {
            id: r.get("id"),
            district: r.get("district"),
            lat: r.get("latitude"),
            lon: r.get("longitude"),
            fill_percentage: r.get("fill_percentage"),
        })
        .collect();

    let (ordered_stops, total_distance_km) = routing::optimize_route(48.8566, 2.3522, stops);

    let stops_json: Vec<Value> = ordered_stops
        .into_iter()
        .map(|s| {
            json!({
                "id": s.id,
                "district": s.district,
                "latitude": s.lat,
                "longitude": s.lon,
                "fill_percentage": s.fill_percentage
            })
        })
        .collect();

    Ok(Json(json!({
        "threshold": threshold,
        "total_distance_km": total_distance_km,
        "stops": stops_json
    })))
}

// --- 3. POST /api/collect ---
#[derive(Deserialize)]
struct CollectRequest {
    container_id: String,
    truck_id: String,
}

async fn post_collect(
    State(pool): State<MySqlPool>,
    Json(payload): Json<CollectRequest>,
) -> Result<Json<Value>, (StatusCode, String)> {
    // Récupère le dernier poids connu
    let last_weight: f64 = sqlx::query_scalar(
        "SELECT CAST(weight_kg AS DOUBLE) FROM measurements WHERE container_id = ? ORDER BY measured_at DESC, id DESC LIMIT 1",
    )
    .bind(&payload.container_id)
    .fetch_optional(&pool)
    .await
    .map_err(|e| (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()))?
    .unwrap_or(0.0);

    // Enregistre la collecte
    sqlx::query(
        "INSERT INTO collections (container_id, truck_id, collected_weight_kg) VALUES (?, ?, ?)",
    )
    .bind(&payload.container_id)
    .bind(&payload.truck_id)
    .bind(last_weight)
    .execute(&pool)
    .await
    .map_err(|e| (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()))?;

    // Remet le conteneur à 0%
    sqlx::query(
        "INSERT INTO measurements (container_id, weight_kg, fill_percentage) VALUES (?, 0.0, 0.0)",
    )
    .bind(&payload.container_id)
    .execute(&pool)
    .await
    .map_err(|e| (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()))?;

    Ok(Json(json!({
        "message": "Collecte enregistrée",
        "container_id": payload.container_id,
        "truck_id": payload.truck_id,
        "weight_collected_kg": last_weight
    })))
}

// --- 4. GET /api/history ---
#[derive(Serialize)]
struct CollectionHistory {
    id: i32,
    container_id: String,
    truck_id: String,
    collected_weight_kg: f64,
    collected_at: String,
}

async fn get_history(
    AuthUser(claims): AuthUser,
    State(pool): State<MySqlPool>,
) -> Result<Json<Vec<CollectionHistory>>, (StatusCode, String)> {
    if claims.role != "admin" {
        return Err((
            StatusCode::FORBIDDEN,
            "Accès réservé aux administrateurs".to_string(),
        ));
    }
    let rows = sqlx::query(
        r#"
        SELECT id, container_id, truck_id,
               CAST(collected_weight_kg AS DOUBLE) AS collected_weight_kg,
               CAST(collected_at AS CHAR) AS collected_at
        FROM collections
        ORDER BY collected_at DESC, id DESC
        LIMIT 50
        "#,
    )
    .fetch_all(&pool)
    .await
    .map_err(|e| (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()))?;

    let history = rows
        .into_iter()
        .map(|r| CollectionHistory {
            id: r.get("id"),
            container_id: r.get("container_id"),
            truck_id: r.get("truck_id"),
            collected_weight_kg: r.get("collected_weight_kg"),
            collected_at: r.get("collected_at"),
        })
        .collect();

    Ok(Json(history))
}

#[derive(Serialize)]
struct NotificationAlert {
    container_id: String,
    district: String,
    fill_percentage: f64,
    message: String,
}

async fn get_notifications(
    AuthUser(_claims): AuthUser,
    State(pool): State<MySqlPool>,
) -> Result<Json<Vec<NotificationAlert>>, (StatusCode, String)> {
    let rows = sqlx::query(
        r#"
        SELECT c.id, c.district,
               CAST(m.fill_percentage AS DOUBLE) AS fill_percentage
        FROM containers c
        JOIN measurements m ON m.id = (
            SELECT id FROM measurements
            WHERE container_id = c.id
            ORDER BY measured_at DESC, id DESC
            LIMIT 1
        )
        WHERE m.fill_percentage >= 80.0
        ORDER BY m.fill_percentage DESC
        "#,
    )
    .fetch_all(&pool)
    .await
    .map_err(|e| (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()))?;

    let alerts = rows
        .into_iter()
        .map(|r| {
            let id: String = r.get("id");
            let district: String = r.get("district");
            let fill: f64 = r.get("fill_percentage");
            NotificationAlert {
                container_id: id.clone(),
                district: district.clone(),
                fill_percentage: fill,
                message: format!("Alerte : {} ({}) est rempli à {:.1}%", id, district, fill),
            }
        })
        .collect();

    Ok(Json(alerts))
}
