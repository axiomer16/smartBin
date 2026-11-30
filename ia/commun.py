"""Code partagé par tous les algorithmes : NE PAS MODIFIER pour ajouter un algo.

Problème (Cap Atlantique) : avant chaque passage prévu d'un camion à un point d'apport, prédire le
taux de remplissage qu'on va trouver (échelle 0-5 relevée à la collecte : 0 vide, 1 ≈ 1/4, 2 ≈ 1/2,
3 ≈ 3/4, 4 plein, 5 débordant). Ça permet de :
  - sauter les passages inutiles (conteneur presque vide)   -> 03_simulation.py
  - rendre obligatoires les points qui seront pleins          -> 04_tournees.py

Protocole identique pour tout le monde (donc comparable) :
  - validation WALK-FORWARD : pour chaque année 2020…2023, on entraîne uniquement sur les années
    d'avant et on teste sur l'année (le modèle ne voit jamais le futur) -> sert à comparer / régler ;
  - modèle final entraîné sur 2016-2022, 2023 sert à régler les seuils de décision,
    2024-2026 = test final, regardé une seule fois ;
  - toujours comparé à des références SANS IA (dernier relevé, moyenne du point).
"""
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, mean_absolute_error, precision_recall_curve

DOSSIER = Path(__file__).parent
DATA = DOSSIER / "data"
RESULTATS = DOSSIER / "resultats"

# Variables connues AVANT le passage (cf. 02_preparer.py)
PASSE = ["taux_p1", "taux_p2", "taux_p3", "delta_p1", "delta_p2", "delta_p3", "vitesse_p1", "vitesse_moy5",
         "vitesse_hist", "taux_hist", "tonnes_jour_p1", "n_cont_p1", "n_passes", "flux_c", "commune_c"]
VARIABLES = PASSE + ["delta", "mois", "semaine", "jour_sem"]     # delta = jours depuis le dernier passage
VARIABLES_SAUT = VARIABLES + ["delta_n1"]                         # + jours jusqu'au passage suivant prévu
CIBLE = "taux"
NOMS_NIVEAUX = {0: "vide", 1: "~1/4", 2: "~1/2", 3: "~3/4", 4: "plein", 5: "débordant"}
PLEIN = 4            # niveau >= 4 : plein
DEBORDE = 4.5        # remplissage cumulé > 4,5 : débordement
FIN_TRAIN, FIN_VAL = "2023-01-01", "2024-01-01"
ANNEES_WALK_FORWARD = (2020, 2021, 2022, 2023)
COULEURS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
ENCRE, ENCRE2, FOND, GRILLE = "#0b0b0b", "#52514e", "#fcfcfb", "#e4e3df"


def charger():
    return pd.read_csv(DATA / "cap_atlantique.csv.gz", parse_dates=["date"])


def decouper(df):
    """train 2016-2022 / validation 2023 / test 2024-2026."""
    return (df[df["date"] < FIN_TRAIN], df[(df["date"] >= FIN_TRAIN) & (df["date"] < FIN_VAL)],
            df[df["date"] >= FIN_VAL])


def candidats_saut(d):
    """Passages pour lesquels on connaît le passage suivant (nécessaire pour simuler un saut)."""
    return d[d["taux_n1"].notna() & d["delta_n1"].between(1, 90)].sort_values(["cle", "date"])


def references(d):
    """Prévisions SANS IA, à battre."""
    return {"Sans IA : dernier relevé": d["taux_p1"].values,
            "Sans IA : moyenne du point": d["taux_hist"].values}


def scores(y, p):
    y_niv, p_niv = np.round(y), np.clip(np.round(p), 0, 5)
    return {"MAE": mean_absolute_error(y, p),
            "niveau exact": np.mean(p_niv == y_niv),
            "à 1 niveau près": np.mean(np.abs(p_niv - y_niv) <= 1),
            "PR-AUC plein": average_precision_score(y >= PLEIN, p)}


def style(ax):
    ax.set_facecolor(FOND)
    ax.grid(color=GRILLE, lw=0.8)
    for s in ax.spines.values():
        s.set_visible(False)


def evaluer(nom, modele):
    """Valide en walk-forward, entraîne, teste sur 2024-2026, sauvegarde tout dans resultats/."""
    RESULTATS.mkdir(exist_ok=True)
    df = charger()
    train, val, test = decouper(df)
    print(f"=== {nom} === train {len(train)} (2016-2022) | validation {len(val)} (2023) | test {len(test)} (2024-2026)")

    # 1. Validation walk-forward
    print("\nValidation walk-forward (MAE, plus bas = mieux) :")
    mae_wf = {nom: []} | {r: [] for r in references(df)}
    for annee in ANNEES_WALK_FORWARD:
        tr, va = df[df["date"].dt.year < annee], df[df["date"].dt.year == annee]
        p = clone(modele).fit(tr[VARIABLES], tr[CIBLE]).predict(va[VARIABLES])
        mae_wf[nom].append(mean_absolute_error(va[CIBLE], p))
        for r, pr in references(va).items():
            mae_wf[r].append(mean_absolute_error(va[CIBLE], pr))
        print(f"  {annee} : {nom} {mae_wf[nom][-1]:.3f} | moyenne du point {mae_wf['Sans IA : moyenne du point'][-1]:.3f}")

    # 2. Modèle final + test unique
    modele.fit(train[VARIABLES], train[CIBLE])
    p_test = modele.predict(test[VARIABLES])

    # 3. Tableau comparatif commun (+ références sans IA)
    fichier = RESULTATS / "comparaison.csv"
    comp = pd.read_csv(fichier, index_col=0) if fichier.exists() else pd.DataFrame()
    for r, pr in references(test).items():
        comp.loc[r, list(scores(test[CIBLE], pr)) + ["MAE walk-forward"]] = [
            *scores(test[CIBLE], pr).values(), np.mean(mae_wf[r])]
    s = scores(test[CIBLE], p_test)
    comp.loc[nom, list(s) + ["MAE walk-forward"]] = [*s.values(), np.mean(mae_wf[nom])]
    comp = comp.astype(float).round(3).sort_values("MAE")
    comp.to_csv(fichier)
    print("\n=== Comparaison de tous les algos (test 2024-2026, resultats/comparaison.csv) ===")
    print(comp.to_string())
    ref = comp.loc["Sans IA : moyenne du point", "MAE"]
    print(f"-> {nom} : {s['MAE'] / ref - 1:+.0%} d'erreur par rapport à la meilleure référence sans IA")

    # 4. Modèle « et si on sautait ce passage ? » : prédit le remplissage cumulé jusqu'au passage suivant
    tr_s = candidats_saut(train)
    modele_saut = clone(modele).fit(tr_s[VARIABLES_SAUT], tr_s["taux"] + tr_s["taux_n1"])

    # 5. Figures : détection des points pleins + importance des variables (par permutation, non biaisée)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), facecolor=FOND)
    ax = axes[0]
    style(ax)
    plein = test[CIBLE] >= PLEIN
    for (lab, pr), c in zip([(nom, p_test), ("Sans IA : moyenne du point", test["taux_hist"].values)],
                            [COULEURS[0], COULEURS[2]]):
        prec, rap, _ = precision_recall_curve(plein, pr)
        ax.plot(rap, prec, color=c, lw=2, label=f"{lab} (PR-AUC {average_precision_score(plein, pr):.2f})")
    ax.axhline(plein.mean(), color=ENCRE2, lw=1, ls=(0, (4, 3)))
    ax.set(xlabel="Rappel (part des points pleins repérés)", ylabel="Précision (alertes justes)",
           xlim=(0, 1), ylim=(0, 1), title="Repérer les points qui seront pleins (test 2024-2026)")
    ax.legend(frameon=False, fontsize=9)
    echant = test.sample(min(8000, len(test)), random_state=42)
    imp = permutation_importance(modele, echant[VARIABLES], echant[CIBLE], n_repeats=3, random_state=42,
                                 scoring="neg_mean_absolute_error")
    imp = pd.Series(imp.importances_mean, index=VARIABLES).sort_values()
    style(axes[1])
    imp.tail(12).plot.barh(ax=axes[1], color=COULEURS[0])
    axes[1].set(title="Importance des variables (hausse de l'erreur si on les mélange)", xlabel="Δ MAE")
    fig.tight_layout()
    nom_fichier = nom.lower().replace(" ", "_")
    fig.savefig(RESULTATS / f"{nom_fichier}.png", dpi=150, facecolor=FOND)
    print("\nVariables les plus utiles :", imp.sort_values(ascending=False).head(5).round(3).to_dict())

    # 6. Sauvegarde -> utilisée par 03_simulation.py et 04_tournees.py
    joblib.dump({"nom": nom, "modele": modele, "modele_saut": modele_saut,
                 "variables": VARIABLES, "variables_saut": VARIABLES_SAUT}, RESULTATS / f"{nom_fichier}.joblib")
    print(f"Figure et modèle enregistrés dans {RESULTATS}")
