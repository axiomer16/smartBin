"""Étape 4 : tournées d'une journée = IA (quels points vider ?) + OR-Tools (qui fait quoi, dans quel ordre ?).

1. Le modèle retenu (resultats/decision.json) prédit le remplissage de chaque passage prévu ce jour-là :
     - prévu >= seuil_obligatoire           -> OBLIGATOIRE
     - peut attendre le passage suivant     -> REPORTÉ (pas de visite)
     - sinon                                -> À FAIRE (facultatif si on manque de conducteurs,
                                               pénalité proportionnelle au remplissage²)
2. Distances sur la vraie route (OSRM si OSRM_URL est défini, cf. distances.py).
3. OR-Tools répartit les points entre conducteurs et calcule les itinéraires (journée max --heures).
4. Comparaison avec l'ancienne méthode et avec « k-means puis itinéraire ».

Usage : python 04_tournees.py [--date 2025-08-12] [--flux Verre] [--conducteurs N] [--heures 7]
                              [--minutes-par-conteneur 6] [--depot 47.3281,-2.4291]
Sortie : resultats/tournees_<date>_<flux>.json (format pour l'API Rust / le site React) + carte PNG.
Hypothèses à dire à l'oral : dépôt supposé à Guérande (position réelle inconnue), 6 min par conteneur,
profil « voiture » d'OSRM (pas de profil camion), calendrier prévu = collectes réelles de ce jour-là.
"""
import argparse
import json
import math

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from commun import (COULEURS, ENCRE, ENCRE2, FOND, GRILLE, NOMS_NIVEAUX, RESULTATS, VARIABLES, VARIABLES_SAUT,
                    charger)
from distances import matrices
from tournees import bilan, kmeans_puis_itineraire, nb_conducteurs_minimal, plus_proche_voisin, resoudre_vrp

arg = argparse.ArgumentParser()
arg.add_argument("--date", default="2025-08-12")
arg.add_argument("--flux", default="Verre")
arg.add_argument("--conducteurs", type=int, default=None, help="par défaut : le minimum nécessaire")
arg.add_argument("--heures", type=float, default=7.0)
arg.add_argument("--minutes-par-conteneur", type=float, default=6.0)
arg.add_argument("--depot", default="47.3281,-2.4291", help="lat,lon (défaut : Guérande, hypothèse)")
a = arg.parse_args()
DEPOT = tuple(float(x) for x in a.depot.split(","))
LIMITE = int(a.heures * 3600)

# 1. Prédictions de l'IA
decision = json.load(open(RESULTATS / "decision.json", encoding="utf-8"))
ia = joblib.load(RESULTATS / decision["modele"])
df = charger()
jour = df[(df["date"] == a.date) & (df["flux"] == a.flux)].copy()
if jour.empty:
    raise SystemExit(f"Aucun passage prévu le {a.date} pour le flux {a.flux}")
non_geo = int(jour["lat"].isna().sum())
jour = jour[jour["lat"].notna()].reset_index(drop=True)
jour["taux_prevu"] = np.clip(ia["modele"].predict(jour[VARIABLES]), 0, 5)
peut_attendre = jour["delta_n1"].between(1, 90).values
cumul = ia["modele_saut"].predict(jour[VARIABLES_SAUT].fillna(0))
jour["statut"] = np.where(jour["taux_prevu"] >= decision["seuil_obligatoire"], "obligatoire",
                          np.where(peut_attendre & (cumul <= decision["seuil_saut"]), "reporté", "à faire"))
print(f"{a.date}, flux {a.flux} : {len(jour) + non_geo} passages prévus ({non_geo} non géolocalisés, ignorés)")
print(f"Décision IA ({ia['nom']}) : {jour.statut.value_counts().to_dict()}")

# 2. Matrices : nœud 0 = dépôt, puis un nœud par passage
lieux = [DEPOT] + list(zip(jour["lat"], jour["lon"]))
dist, duree, source = matrices(lieux)
service = np.r_[0, jour["n_cont"].values * a.minutes_par_conteneur * 60]
latlon = np.array(lieux)
print(f"Distances : {source}\n")
tous = list(range(1, len(lieux)))
a_visiter = [i + 1 for i in np.where(jour["statut"] != "reporté")[0]]
oblig = np.r_[False, (jour["statut"] == "obligatoire").values]
penal = np.r_[0, 3000 * jour["taux_prevu"].values ** 2]          # mètres « payés » si on laisse le point


def ligne(nom, tournees, nb_points):
    b = bilan(tournees, dist, duree, service)
    servis = sum(x["arrets"] for x in b)
    h_max = max(x["heures"] for x in b)
    print(f"  {nom:55s} {servis:3d}/{nb_points} points | {len(b)} conducteur(s) | "
          f"{sum(x['km'] for x in b):6.1f} km | journée max {h_max:4.1f} h" + ("  <- DÉPASSE" if h_max > a.heures else ""))
    return b


# 3. Comparaisons
print("Comparaison :")
ligne("Ancien projet : 1 camion, plus proche voisin, tout", [plus_proche_voisin(dist, tous)], len(tous))
k_tout = nb_conducteurs_minimal(dist, duree, service, LIMITE, noeuds=tous)
ligne(f"Sans IA : tous les passages, OR-Tools", resoudre_vrp(dist, duree, service, k_tout, LIMITE, noeuds=tous), len(tous))
k = a.conducteurs or nb_conducteurs_minimal(dist, duree, service, LIMITE, noeuds=a_visiter)
tours_km = kmeans_puis_itineraire(dist, duree, service, latlon, a_visiter, k)
bilan_km = ligne(f"IA + k-means ({k} zones) puis itinéraire", tours_km, len(a_visiter))
tours = resoudre_vrp(dist, duree, service, k, LIMITE, noeuds=a_visiter, obligatoires=oblig, penalites=penal, secondes=30)
if tours is None:
    raise SystemExit("Impossible : même les points obligatoires ne tiennent pas dans la journée. Ajouter un conducteur.")
final = ligne(f"IA + OR-Tools avec priorités (RETENU)", tours, len(a_visiter))
servis = {i for r in tours for i in r} - {0}
laisses = [i for i in a_visiter if i not in servis]
if laisses:
    print(f"  -> faute de temps, {len(laisses)} point(s) facultatif(s) laissé(s) "
          f"(remplissage prévu moyen {jour.loc[[i - 1 for i in laisses], 'taux_prevu'].mean():.1f}/5) ; "
          f"obligatoires servis : {int(oblig[list(servis)].sum())}/{int(oblig.sum())}")

# 4. Export pour l'API Rust / le site React
def arret(i, ordre):
    r = jour.iloc[i - 1]
    return {"ordre": ordre, "commune": r.commune, "adresse": r.adresse, "lat": r.lat, "lon": r.lon,
            "conteneurs": int(r.n_cont), "remplissage_prevu": round(float(r.taux_prevu), 2),
            "niveau_prevu": NOMS_NIVEAUX[int(round(r.taux_prevu))], "statut": r.statut}


sortie = {
    "date": a.date, "flux": a.flux, "depot": {"lat": DEPOT[0], "lon": DEPOT[1]}, "distances": source,
    "modele": ia["nom"], "conducteurs": [
        {"conducteur": c + 1, "km": round(b["km"], 1), "heures": round(b["heures"], 2),
         "arrets": [arret(i, o) for o, i in enumerate(r[1:-1], start=1)]}
        for c, (r, b) in enumerate(zip(tours, final))],
    "reportes_par_ia": [arret(i + 1, None) for i in np.where(jour["statut"] == "reporté")[0]],
    "laisses_faute_de_temps": [arret(i, None) for i in laisses],
}
nom_f = f"tournees_{a.date}_{a.flux.lower().replace(' ', '_')}"
json.dump(sortie, open(RESULTATS / f"{nom_f}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# 5. Carte
fig, ax = plt.subplots(figsize=(7.5, 8), facecolor=FOND)
ax.set_facecolor(FOND)
rep = jour[jour["statut"] == "reporté"]
ax.scatter(rep["lon"], rep["lat"], s=30, color=GRILLE, edgecolor=ENCRE2, linewidth=0.6, zorder=1,
           label=f"reporté par l'IA ({len(rep)})")
for c, (r, b) in enumerate(zip(tours, final)):
    if len(r) <= 2:
        continue
    coul = COULEURS[c % len(COULEURS)]
    ax.plot(latlon[r, 1], latlon[r, 0], "-", color=coul, lw=1.5, zorder=2)
    ax.scatter(latlon[r[1:-1], 1], latlon[r[1:-1], 0], s=40, color=coul, edgecolor=FOND, linewidth=1.5, zorder=3,
               label=f"conducteur {c + 1} : {b['arrets']} arrêts, {b['km']:.0f} km, {b['heures']:.1f} h")
ob = [i for i in a_visiter if oblig[i]]
ax.scatter(latlon[ob, 1], latlon[ob, 0], s=110, facecolor="none", edgecolor=ENCRE, linewidth=1.2, zorder=4,
           label="obligatoire (prévu plein)")
ax.scatter(DEPOT[1], DEPOT[0], marker="s", s=90, color=ENCRE, edgecolor=FOND, linewidth=2, zorder=5, label="dépôt (supposé)")
ax.set_aspect(1 / math.cos(math.radians(DEPOT[0])))
ax.set_xticks([]), ax.set_yticks([])
for s_ in ax.spines.values():
    s_.set_color(GRILLE)
ax.set_title(f"Tournées du {a.date} — {a.flux} — {sum(b['km'] for b in final):.0f} km\n"
             "(tracés en ligne droite, distances calculées sur la route)", fontsize=10, color=ENCRE)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=1, fontsize=8, frameon=False)
fig.tight_layout()
fig.savefig(RESULTATS / f"{nom_f}.png", dpi=150, facecolor=FOND)
# 6. Figure : k-means puis itinéraire vs OR-Tools (mêmes points, mêmes conducteurs)
fig, axes = plt.subplots(1, 2, figsize=(12, 6.5), facecolor=FOND)
for ax, (titre_f, tt, bb) in zip(axes, [("k-means puis itinéraire", tours_km, bilan_km), ("OR-Tools", tours, final)]):
    ax.set_facecolor(FOND)
    for c, (r, b) in enumerate(zip(tt, bb)):
        if len(r) <= 2:
            continue
        coul = COULEURS[c % len(COULEURS)]
        ax.plot(latlon[r, 1], latlon[r, 0], "-", color=coul, lw=1.5, zorder=1)
        ax.scatter(latlon[r[1:-1], 1], latlon[r[1:-1], 0], s=34, color=coul, edgecolor=FOND, linewidth=1.5, zorder=2,
                   label=f"conducteur {c + 1} : {b['km']:.0f} km, {b['heures']:.1f} h")
    ax.scatter(DEPOT[1], DEPOT[0], marker="s", s=90, color=ENCRE, edgecolor=FOND, linewidth=2, zorder=3, label="dépôt")
    ax.set_aspect(1 / math.cos(math.radians(DEPOT[0])))
    ax.set_xticks([]), ax.set_yticks([])
    for s_ in ax.spines.values():
        s_.set_color(GRILLE)
    ax.set_title(f"{titre_f} : {sum(b['km'] for b in bb):.0f} km au total", fontsize=11, color=ENCRE)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, fontsize=8.5, frameon=False)
fig.suptitle(f"{a.date}, {a.flux} : {len(a_visiter)} points, {k} conducteurs "
             "(tracés en ligne droite, distances calculées sur la route)", color=ENCRE2, fontsize=10)
fig.tight_layout()
fig.savefig(RESULTATS / f"{nom_f}_kmeans_vs_ortools.png", dpi=150, facecolor=FOND)
print(f"\nTournées enregistrées : {RESULTATS / (nom_f + '.json')} (+ cartes .png)")
