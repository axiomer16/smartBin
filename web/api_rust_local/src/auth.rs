use axum::{
    async_trait,
    extract::{FromRequestParts, State},
    http::{request::Parts, StatusCode},
    Json,
};
use bcrypt::{hash, verify, DEFAULT_COST};
use jsonwebtoken::{decode, encode, DecodingKey, EncodingKey, Header, Validation};
use serde::{Deserialize, Serialize};
use sqlx::{MySqlPool, Row};
use std::time::{SystemTime, UNIX_EPOCH};

const JWT_SECRET: &[u8] = b"smart_waste_super_secret_key_change_in_prod";

#[derive(Deserialize)]
pub struct LoginRequest {
    pub username: String,
    pub password: String,
}

#[derive(Serialize)]
pub struct LoginResponse {
    pub token: String,
    pub username: String,
    pub role: String,
    pub truck_id: Option<String>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Claims {
    pub sub: String,
    pub role: String,
    pub truck_id: Option<String>,
    pub exp: usize,
}

/// Crée 2 comptes par défaut (admin et chauffeur1) s'ils n'existent pas
pub async fn seed_default_users(pool: &MySqlPool) -> Result<(), sqlx::Error> {
    let admin_hash = hash("admin123", DEFAULT_COST).expect("Erreur hash bcrypt");
    let driver_hash = hash("driver123", DEFAULT_COST).expect("Erreur hash bcrypt");

    sqlx::query(
        "INSERT IGNORE INTO users (username, password_hash, role, truck_id) VALUES (?, ?, 'admin', NULL)"
    )
    .bind("admin")
    .bind(admin_hash)
    .execute(pool)
    .await?;

    sqlx::query(
        "INSERT IGNORE INTO users (username, password_hash, role, truck_id) VALUES (?, ?, 'driver', 'CAMION-01')"
    )
    .bind("chauffeur1")
    .bind(driver_hash)
    .execute(pool)
    .await?;

    Ok(())
}

/// Endpoint POST /api/login
pub async fn login(
    State(pool): State<MySqlPool>,
    Json(payload): Json<LoginRequest>,
) -> Result<Json<LoginResponse>, (StatusCode, String)> {
    let row =
        sqlx::query("SELECT username, password_hash, role, truck_id FROM users WHERE username = ?")
            .bind(&payload.username)
            .fetch_optional(&pool)
            .await
            .map_err(|e| (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()))?;

    let row = match row {
        Some(r) => r,
        None => {
            return Err((
                StatusCode::UNAUTHORIZED,
                "Identifiants invalides".to_string(),
            ))
        }
    };

    let password_hash: String = row.get("password_hash");
    let valid = verify(&payload.password, &password_hash)
        .map_err(|e| (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()))?;

    if !valid {
        return Err((
            StatusCode::UNAUTHORIZED,
            "Identifiants invalides".to_string(),
        ));
    }

    let username: String = row.get("username");
    let role: String = row.get("role");
    let truck_id: Option<String> = row.get("truck_id");

    // Expiration dans 24h
    let expiration = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_secs() as usize
        + 24 * 3600;

    let claims = Claims {
        sub: username.clone(),
        role: role.clone(),
        truck_id: truck_id.clone(),
        exp: expiration,
    };

    let key = EncodingKey::from_secret(JWT_SECRET)
        .map_err(|e| (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()))?;

    let token = encode(&Header::default(), &claims, &key)
        .map_err(|e| (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()))?;

    Ok(Json(LoginResponse {
        token,
        username,
        role,
        truck_id,
    }))
}

pub struct AuthUser(pub Claims);

#[async_trait]
impl<S> FromRequestParts<S> for AuthUser
where
    S: Send + Sync,
{
    type Rejection = (StatusCode, String);

    async fn from_request_parts(parts: &mut Parts, _state: &S) -> Result<Self, Self::Rejection> {
        let auth_header = parts
            .headers
            .get("Authorization")
            .and_then(|v| v.to_str().ok())
            .ok_or((
                StatusCode::UNAUTHORIZED,
                "Header Authorization manquant".to_string(),
            ))?;

        let token = auth_header.strip_prefix("Bearer ").ok_or((
            StatusCode::UNAUTHORIZED,
            "Format Bearer invalide".to_string(),
        ))?;

        let decoding_key = DecodingKey::from_secret(JWT_SECRET).map_err(|_| {
            (
                StatusCode::INTERNAL_SERVER_ERROR,
                "Erreur clé JWT".to_string(),
            )
        })?;

        let token_data =
            decode::<Claims>(token, &decoding_key, &Validation::default()).map_err(|_| {
                (
                    StatusCode::UNAUTHORIZED,
                    "Token JWT invalide ou expiré".to_string(),
                )
            })?;

        Ok(AuthUser(token_data.claims))
    }
}
