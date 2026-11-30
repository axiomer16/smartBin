"""Étape 3 : calcul des tournées + simulation sur 2021 (tournées fixes vs chaque modèle d'IA).

Prend automatiquement TOUS les modèles entraînés (resultats/*.joblib, créés par les algo_*.py).
Chaque jour J de 2021, on décide quelles poubelles visiter, on calcule la tournée de chaque
quartier (1 camion par quartier) et on regarde ce qu'il se passe réellement à J+1.

Hypothèses (à dire à l'oral) :
- dépôt des camions = centre de chaque quartier (position réelle inconnue) ;
- distances à vol d'oiseau (pas de réseau routier) ;
- une poubelle « a besoin » d'une collecte si elle est pleine aujourd'hui ou le sera demain.
"""
from math import asin, cos, radians, sin, sqrt

import joblib
import matplotlib.pyplot as plt
import pandas as pd

from commun import CIBLE, RESULTATS, VARIABLES, charger


def distance_km(a, b):
    """Distance à vol d'oiseau entre deux points (lat, lon) - formule de haversine."""
    lat1, lon1, lat2, lon2 = map(radians, (*a, *b))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(h))


def tournee(depot, points):
    """Plus proche voisin : depuis le dépôt, on va toujours à la poubelle la plus proche,
    puis on revient au dépôt. Renvoie (ordre de passage, km)."""
    restants, position, ordre, km = list(points), depot, [], 0.0
    while restants:
        suivant = min(restants, key=lambda p: distance_km(position, p))
        km += distance_km(position, suivant)
        ordre.append(suivant)
        restants.remove(suivant)
        position = suivant
    if ordre:
        km += distance_km(position, depot)
    return ordre, km


def simuler(df, colonne_visite):
    """Rejoue l'année : km parcourus, visites, visites inutiles, poubelles pleines manquées."""
    km = inutiles = manquees = visites = 0
    for (date, quartier), jour in df.groupby(["date", "quartier"]):
        a_visiter = jour[jour[colonne_visite]]
        km += tournee(tuple(depots.loc[quartier]), list(zip(a_visiter["lat"], a_visiter["lon"])))[1]
        visites += len(a_visiter)
        inutiles += (~a_visiter["besoin"]).sum()
        manquees += (jour["besoin"] & ~jour[colonne_visite]).sum()
    return {"km": round(km), "visites": visites, "visites inutiles": inutiles, "pleines manquées": manquees}


# 1. Données 2021 : toutes les poubelles, pleines ou non
df = charger("journalier.csv")
df = df[df["date"] >= "2021-01-01"].copy()
df["pleine"] = df["remplissage"] >= df["seuil"]
df["besoin"] = df["pleine"] | (df[CIBLE] == 1)          # vérité terrain
depots = df.groupby("quartier")[["lat", "lon"]].mean()

# 2. Tournées fixes : toutes les poubelles tous les k jours
resultats = {}
numero_jour = (df["date"] - df["date"].min()).dt.days
for k in (1, 2, 3):
    df[f"fixe_{k}"] = numero_jour % k == 0
    resultats["Tournée fixe tous les jours" if k == 1 else f"Tournée fixe tous les {k} jours"] = simuler(df, f"fixe_{k}")

# 3. Chaque modèle d'IA : poubelles déjà pleines (capteur) + celles que l'IA prédit pleines demain
fichiers = sorted(RESULTATS.glob("*.joblib"))
if not fichiers:
    raise SystemExit("Aucun modèle trouvé : lancer d'abord un algo_*.py")
for fichier in fichiers:
    sauvegarde = joblib.load(fichier)
    colonne = f"visite_{fichier.stem}"
    df[colonne] = df["pleine"] | (sauvegarde["modele"].predict(df[VARIABLES]) == 1)
    resultats[f"Capteur + {sauvegarde['nom']}"] = simuler(df, colonne)

tableau = pd.DataFrame(resultats).T
print(f"Simulation 2021 : {df.date.nunique()} jours, {df.id_bac.nunique()} poubelles, 2 quartiers\n")
print(tableau.to_string())
tableau.to_csv(RESULTATS / "simulation_2021.csv")

# 4. Figure : exemple de tournée (meilleur modèle = le moins de poubelles pleines manquées)
modeles = tableau[tableau.index.str.startswith("Capteur")]
meilleur = modeles["pleines manquées"].idxmin()
colonne = f"visite_{fichiers[list(modeles.index).index(meilleur)].stem}"
jour_exemple = df.groupby("date")[colonne].sum().idxmax()
exemple = df[df["date"] == jour_exemple]
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
for ax, (quartier, groupe) in zip(axes, exemple.groupby("quartier")):
    depot = tuple(depots.loc[quartier])
    a_visiter = groupe[groupe[colonne]]
    ordre, km = tournee(depot, list(zip(a_visiter["lat"], a_visiter["lon"])))
    chemin = [depot, *ordre, depot]
    ax.plot([p[1] for p in chemin], [p[0] for p in chemin], "-", color="#2a7ab9", zorder=1)
    ax.scatter(groupe["lon"], groupe["lat"], c="lightgrey", s=60, label="non visitée", zorder=2)
    ax.scatter(a_visiter["lon"], a_visiter["lat"], c="#d9534f", s=60, label="à collecter", zorder=3)
    ax.scatter(depot[1], depot[0], marker="s", c="black", s=80, label="dépôt", zorder=4)
    ax.set_title(f"{quartier} - {jour_exemple.date()} - {km:.1f} km")
    ax.set_xticks([]), ax.set_yticks([])
    ax.legend(loc="best", fontsize=8)
fig.suptitle(meilleur)
fig.tight_layout()
fig.savefig(RESULTATS / "exemple_tournee.png", dpi=150)
print(f"\nTableau et exemple de tournée ({meilleur}) enregistrés dans {RESULTATS}")
