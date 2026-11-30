"""Étape 2 : nettoie les données brutes et crée le jeu d'entraînement data/dataset.csv.

Une ligne = une poubelle un jour donné, avec ce qu'on sait ce jour-là (variables d'entrée)
et ce qu'il se passe le lendemain (cibles à prédire).
"""
import json
from pathlib import Path

import pandas as pd

DOSSIER = Path(__file__).parent / "data"

# 1. Lecture du GeoJSON -> tableau
with open(DOSSIER / "raw" / "wyndham_smartbin_filllevel.json", encoding="utf-8-sig") as f:
    features = json.load(f)["features"]
df = pd.DataFrame([{
    "id_bac": ft["properties"]["serialNumber"],
    "nom": ft["properties"]["description"],
    "date": ft["properties"]["timestamp"],
    "remplissage": ft["properties"]["latestFullness"] * 10,      # échelle 0-10 -> %
    "seuil": ft["properties"]["fullnessThreshold"] * 10,         # seuil d'alerte en %
    "lat": ft["geometry"]["coordinates"][1],
    "lon": ft["geometry"]["coordinates"][0],
} for ft in features])
df["date"] = pd.to_datetime(df["date"])
print(f"Brut : {len(df)} lignes, {df.id_bac.nunique()} poubelles")

# 2. Nettoyage
df["type_dechet"] = df["nom"].str.contains(" G ").map({True: "ordures", False: "recyclage"})  # G / R
df = df.drop_duplicates(["id_bac", "date"], keep="last")  # 1 mesure par poubelle et par jour
df["quartier"] = df["nom"].str.contains("Point Cook").map({True: "Point Cook", False: "Werribee"})
df = df.sort_values(["id_bac", "date"]).reset_index(drop=True)

# 3. Variables d'entrée (uniquement ce qui est connu le jour J)
g = df.groupby("id_bac")
df["remplissage_j1"] = g["remplissage"].shift(1)          # remplissage la veille
df["remplissage_j2"] = g["remplissage"].shift(2)          # remplissage l'avant-veille
df["jour_semaine"] = df["date"].dt.dayofweek              # 0 = lundi
df["mois"] = df["date"].dt.month
# nombre de jours depuis le dernier vidage (remplissage revenu à 0)
vide = (df["remplissage"] == 0).astype(int)
groupe_cycle = vide.groupby(df["id_bac"]).cumsum()
df["jours_depuis_vidage"] = df.groupby(["id_bac", groupe_cycle]).cumcount()

# 4. Cibles (le lendemain J+1)
df["remplissage_demain"] = g["remplissage"].shift(-1)                    # régression
df["a_collecter_demain"] = (df["remplissage_demain"] >= df["seuil"]).astype(int)  # classification

# On ne garde que les lignes où J-2, J-1, J et J+1 sont des jours consécutifs
ecart_avant = g["date"].diff(2).dt.days
ecart_apres = (g["date"].shift(-1) - df["date"]).dt.days
df = df[(ecart_avant == 2) & (ecart_apres == 1)].dropna()

colonnes = ["date", "id_bac", "nom", "type_dechet", "quartier", "lat", "lon", "seuil",
            "remplissage_j2", "remplissage_j1", "remplissage", "jours_depuis_vidage",
            "jour_semaine", "mois", "remplissage_demain", "a_collecter_demain"]
df = df[colonnes].astype({"remplissage_j2": int, "remplissage_j1": int, "remplissage_demain": int})
# Version complète (toutes les poubelles, pleines ou non) : sert à la simulation des tournées
df.to_csv(DOSSIER / "journalier.csv", index=False)

# Une poubelle déjà pleine (>= seuil) doit être collectée : pas besoin d'IA, le capteur suffit.
# De plus, Wyndham la vidait dès l'alerte, donc "demain" vaut souvent 0 : ces lignes reflètent
# leur politique de collecte et non le remplissage. On ne garde que les poubelles pas encore pleines.
df = df[df["remplissage"] < df["seuil"]]
df.to_csv(DOSSIER / "dataset.csv", index=False)

print(f"Final : {len(df)} lignes, {df.id_bac.nunique()} poubelles, "
      f"du {df.date.min().date()} au {df.date.max().date()}")
print(f"Part des cas 'à collecter demain' : {df.a_collecter_demain.mean():.1%}")
print(df.groupby("type_dechet")["id_bac"].agg(lignes="size", poubelles="nunique"))
print(f"-> {DOSSIER / 'dataset.csv'}")
