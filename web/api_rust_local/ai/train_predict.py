import os
import sys
from urllib.parse import urlparse

import joblib
import pandas as pd
import pymysql
from dotenv import load_dotenv
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

# 1. Connexion à MariaDB via le .env existant
load_dotenv()
url = urlparse(os.getenv("DATABASE_URL"))

conn = pymysql.connect(
    host=str(url.hostname or "127.0.0.1"),
    port=url.port or 3306,
    user=str(url.username or "root"),
    password=str(url.password or ""),
    database=str(url.path or "").lstrip("/"),
)

# 2. Chargement des données
query = """
SELECT c.id, c.district, c.priority_level, m.weight_kg, m.fill_percentage,
       HOUR(m.measured_at) AS hour, DAYOFWEEK(m.measured_at) AS day_of_week
FROM measurements m
JOIN containers c ON m.container_id = c.id
"""
df = pd.read_sql(query, conn)
conn.close()

if len(df) < 10:
    print("Pas assez de données. Lance d'abord : cargo run -- simulate --count 30")
    sys.exit(1)

# 3. Préparation des features (encodage du quartier)
df_encoded = pd.get_dummies(df, columns=["district"], drop_first=False)
feature_cols = ["priority_level", "hour", "day_of_week"] + [
    c for c in df_encoded.columns if c.startswith("district_")
]
X = df_encoded[feature_cols]
y = df_encoded["fill_percentage"]

# 4. Entraînement & Évaluation
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

preds = model.predict(X_test)
print(f"Modèle entraîné sur {len(X_train)} mesures.")
print(f"MAE (Erreur absolue moyenne) : {mean_absolute_error(y_test, preds):.2f}%")
print(f"R² (Score) : {r2_score(y_test, preds):.2f}")

# 5. Sauvegarde du modèle
os.makedirs("ai/models", exist_ok=True)
joblib.dump(model, "ai/models/fill_predictor.joblib")
print("Modèle sauvegardé dans ai/models/fill_predictor.joblib")
