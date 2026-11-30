"""Étape 2 : nettoie les données brutes et crée les jeux de travail dans data/.

Cap Atlantique (partie IA principale)
  data/cap_atlantique.csv.gz : 1 ligne = 1 passage d'un camion à un point d'apport (par flux),
                               avec ce qu'on savait AVANT le passage (variables) et le remplissage relevé (cible)
Wyndham (partie capteurs)
  data/wyndham_journalier.csv : toutes les poubelles, tous les jours complets (simulation)
  data/wyndham.csv            : poubelles pas encore pleines (entraînement « pleine demain ? »)

Règle d'or : une variable ne doit utiliser que le passé (sinon le modèle « voit le futur »).
"""
import json
import unicodedata
from pathlib import Path

import pandas as pd

DOSSIER = Path(__file__).parent / "data"
BRUT = DOSSIER / "raw"


def cle_site(commune, adresse):
    """Clé texte normalisée (sans accents ni ponctuation) pour relier collectes et coordonnées GPS."""
    def norm(s):
        s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper()
        return " ".join(s.replace("'", " ").replace("-", " ").split())
    return norm(commune) + "|" + norm(adresse)


def lire_cap(nom):
    d = pd.read_csv(BRUT / nom, sep=";", encoding="utf-8-sig")
    d.columns = [c.strip("﻿") for c in d.columns]
    return d


# ==============================================================================================
# 1. Cap Atlantique
# ==============================================================================================
def preparer_cap_atlantique():
    t = lire_cap("cap_tonnage_pav.csv")
    print(f"[Cap Atlantique] brut : {len(t)} collectes de conteneurs")
    t["date"] = pd.to_datetime(t["DATE_COLLECTE"])
    t = t.dropna(subset=["TAUX_REMPLISSAGE"])
    t["flux"] = t["FLUX"].fillna("Non renseigné")

    # Plusieurs conteneurs du même flux au même point le même jour -> 1 passage
    g = (t.groupby(["COMMUNE", "ADRESSE_PAV", "flux", "date"])
           .agg(taux=("TAUX_REMPLISSAGE", "mean"), tonnage=("TONNAGE", "sum"), n_cont=("TONNAGE", "size"))
           .reset_index().rename(columns={"COMMUNE": "commune", "ADRESSE_PAV": "adresse"})
           .sort_values(["commune", "adresse", "flux", "date"]).reset_index(drop=True))
    g["cle"] = g.groupby(["commune", "adresse", "flux"]).ngroup()
    gp = g.groupby("cle")

    # Variables connues AVANT le passage (uniquement le passé)
    g["delta"] = gp["date"].diff().dt.days                          # jours depuis le passage précédent
    g["vitesse"] = g["taux"] / g["delta"]                           # niveaux de remplissage gagnés par jour
    for k in (1, 2, 3):
        g[f"taux_p{k}"] = gp["taux"].shift(k)
        g[f"delta_p{k}"] = gp["delta"].shift(k)
    g["vitesse_p1"] = gp["vitesse"].shift(1)
    g["vitesse_moy5"] = gp["vitesse"].transform(lambda s: s.shift(1).rolling(5, min_periods=1).mean())
    g["vitesse_hist"] = gp["vitesse"].transform(lambda s: s.shift(1).expanding().mean())
    g["taux_hist"] = gp["taux"].transform(lambda s: s.shift(1).expanding().mean())
    g["tonnes_jour_p1"] = gp["tonnage"].shift(1) / g["delta_p1"]
    g["n_cont_p1"] = gp["n_cont"].shift(1)
    g["n_passes"] = gp.cumcount()
    g["mois"] = g["date"].dt.month
    g["semaine"] = g["date"].dt.isocalendar().week.astype(int)
    g["jour_sem"] = g["date"].dt.dayofweek
    g["flux_c"] = g["flux"].astype("category").cat.codes            # codes stables : ordre alphabétique
    g["commune_c"] = g["commune"].astype("category").cat.codes
    # Passage suivant (sert UNIQUEMENT à évaluer « et si on sautait ce passage ? », jamais comme variable)
    g["taux_n1"] = gp["taux"].shift(-1)
    g["delta_n1"] = gp["delta"].shift(-1)

    # Coordonnées GPS des sites (jointure par commune + adresse normalisées)
    coords = {}
    for nom in ("cap_pav_colonnes.csv", "cap_pav_points.csv"):
        for r in lire_cap(nom).itertuples():
            coords.setdefault(cle_site(r.COMMUNE, r.SITE), (float(r.LAT), float(r.LONG)))
    paires = g[["commune", "adresse"]].drop_duplicates()
    paires["cle_site"] = [cle_site(c, a) for c, a in zip(paires.commune, paires.adresse)]
    g = g.merge(paires, on=["commune", "adresse"])
    g["lat"] = g["cle_site"].map(lambda k: coords.get(k, (None, None))[0])
    g["lon"] = g["cle_site"].map(lambda k: coords.get(k, (None, None))[1])

    # Lignes exploitables : un passage précédent connu, délai raisonnable
    g = g[g["delta"].between(1, 90) & g["taux_p1"].notna() & g["vitesse_hist"].notna()].copy()
    g["vitesse"] = g["vitesse"].clip(upper=5)
    g = g.drop(columns=["tonnage"])               # tonnage du passage = mesuré APRÈS -> jamais en variable
    g.to_csv(DOSSIER / "cap_atlantique.csv.gz", index=False)

    geo = g["lat"].notna()
    print(f"[Cap Atlantique] final : {len(g)} passages, {g.cle.nunique()} couples (point, flux), "
          f"du {g.date.min().date()} au {g.date.max().date()} ; {geo.mean():.0%} géolocalisés "
          f"({g[g.date >= '2024-01-01'].lat.notna().mean():.0%} depuis 2024)")
    print(f"  -> {DOSSIER / 'cap_atlantique.csv.gz'}")


# ==============================================================================================
# 2. Wyndham (capteurs)
# ==============================================================================================
def preparer_wyndham():
    with open(BRUT / "wyndham_smartbin_filllevel.json", encoding="utf-8-sig") as f:
        features = json.load(f)["features"]
    df = pd.DataFrame([{
        "id_bac": str(ft["properties"]["serialNumber"]),
        "nom": ft["properties"]["description"],
        "date": ft["properties"]["timestamp"],
        "remplissage": ft["properties"]["latestFullness"] * 10,      # échelle 0-10 -> %
        "seuil": ft["properties"]["fullnessThreshold"] * 10,         # seuil d'alerte en %
        "lat": ft["geometry"]["coordinates"][1],
        "lon": ft["geometry"]["coordinates"][0],
    } for ft in features])
    df["date"] = pd.to_datetime(df["date"])
    print(f"\n[Wyndham] brut : {len(df)} mesures, {df.id_bac.nunique()} poubelles")

    df["type_dechet"] = df["nom"].str.contains(" G ").map({True: "ordures", False: "recyclage"})  # G / R
    # Correction : 1511192 est étiquetée « General Practice R » mais c'est une poubelle G :
    # n° de série dans la plage des G (1511190-1511205), remplissage moyen 31 % comme les G (R : 22-25 %),
    # et sinon cet emplacement aurait 2 poubelles R et aucune G.
    df.loc[df["id_bac"] == "1511192", "type_dechet"] = "ordures"
    df = df.drop_duplicates(["id_bac", "date"], keep="last")
    df["quartier"] = df["nom"].str.contains("Point Cook").map({True: "Point Cook", False: "Werribee"})
    df["emplacement"] = (df["nom"].str.replace(r" [GR] ", " ", regex=True)
                         .str.replace(" - General Waste", "", regex=False))
    df = df.sort_values(["id_bac", "date"]).reset_index(drop=True)

    g = df.groupby("id_bac")
    df["remplissage_j1"] = g["remplissage"].shift(1)
    df["remplissage_j2"] = g["remplissage"].shift(2)
    df["jour_semaine"] = df["date"].dt.dayofweek
    df["mois"] = df["date"].dt.month
    vide = (df["remplissage"] == 0).astype(int)
    df["jours_depuis_vidage"] = df.groupby(["id_bac", vide.groupby(df["id_bac"]).cumsum()]).cumcount()
    # Nouvelles variables (passé + jour J uniquement)
    ecart_j1 = g["date"].diff().dt.days
    df["vitesse"] = df["remplissage"] - df["remplissage_j1"]
    df["hausse"] = df["vitesse"].clip(lower=0).where(ecart_j1 == 1)
    df["hausse_moy_7j"] = (df.set_index("date").groupby("id_bac")["hausse"]
                           .rolling("7D").mean().reset_index(drop=True).values)
    somme = df.groupby(["emplacement", "date"])[["remplissage", "vitesse"]].transform("sum")
    nb = df.groupby(["emplacement", "date"])["remplissage"].transform("size")
    df["jumeau"] = ((somme["remplissage"] - df["remplissage"]) / (nb - 1)).where(nb > 1).fillna(-1)
    df["jumeau_vitesse"] = ((somme["vitesse"] - df["vitesse"]) / (nb - 1)).where(nb > 1).fillna(-1)
    # Cibles (lendemain)
    df["remplissage_demain"] = g["remplissage"].shift(-1)
    df["a_collecter_demain"] = (df["remplissage_demain"] >= df["seuil"]).astype(int)

    ecart_avant = g["date"].diff(2).dt.days
    ecart_apres = (g["date"].shift(-1) - df["date"]).dt.days
    df = df[(ecart_avant == 2) & (ecart_apres == 1)].dropna(subset=["remplissage_j2", "remplissage_demain",
                                                                    "hausse_moy_7j"])
    colonnes = ["date", "id_bac", "nom", "emplacement", "type_dechet", "quartier", "lat", "lon", "seuil",
                "remplissage_j2", "remplissage_j1", "remplissage", "jours_depuis_vidage", "jour_semaine", "mois",
                "vitesse", "hausse_moy_7j", "jumeau", "jumeau_vitesse", "remplissage_demain", "a_collecter_demain"]
    df = df[colonnes].astype({"remplissage_j2": int, "remplissage_j1": int, "remplissage_demain": int})
    df.to_csv(DOSSIER / "wyndham_journalier.csv", index=False)
    # Une poubelle déjà pleine se collecte sans IA (le capteur suffit) et Wyndham la vidait dès l'alerte
    # (biais de leur politique) : on n'entraîne que sur les poubelles pas encore pleines.
    df = df[df["remplissage"] < df["seuil"]]
    df.to_csv(DOSSIER / "wyndham.csv", index=False)
    print(f"[Wyndham] final : {len(df)} lignes, {df.id_bac.nunique()} poubelles, "
          f"{df.a_collecter_demain.mean():.1%} « à collecter demain »")
    print(df.groupby("type_dechet")["id_bac"].agg(lignes="size", poubelles="nunique").to_string())


if __name__ == "__main__":
    preparer_cap_atlantique()
    preparer_wyndham()
