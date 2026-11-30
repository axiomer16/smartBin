"""Code partagé par tous les algorithmes : NE PAS MODIFIER pour ajouter un algo.

Il charge les données, fait le découpage 2018-2020 / 2021, entraîne le modèle donné,
l'évalue avec les mêmes métriques pour tout le monde et sauvegarde les résultats.
"""
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import ConfusionMatrixDisplay, f1_score, precision_score, recall_score

DOSSIER = Path(__file__).parent
RESULTATS = DOSSIER / "resultats"
VARIABLES = ["remplissage", "remplissage_j1", "remplissage_j2", "jours_depuis_vidage",
             "seuil", "jour_semaine", "mois", "recyclage", "point_cook"]
CIBLE = "a_collecter_demain"


def charger(fichier="dataset.csv"):
    """Lit un fichier de data/ et convertit le texte en 0/1 pour les modèles."""
    df = pd.read_csv(DOSSIER / "data" / fichier, parse_dates=["date"])
    df["recyclage"] = (df["type_dechet"] == "recyclage").astype(int)
    df["point_cook"] = (df["quartier"] == "Point Cook").astype(int)
    return df


def _scores(y, pred):
    return {"précision": precision_score(y, pred), "rappel": recall_score(y, pred), "F1": f1_score(y, pred)}


def evaluer(nom, modele):
    """Entraîne `modele` sur 2018-2020, l'évalue sur 2021 et sauvegarde tout dans resultats/."""
    RESULTATS.mkdir(exist_ok=True)
    df = charger()
    train, test = df[df["date"] < "2021-01-01"], df[df["date"] >= "2021-01-01"]

    modele.fit(train[VARIABLES], train[CIBLE])
    pred = modele.predict(test[VARIABLES])

    # Scores (global + par type de déchet)
    scores = _scores(test[CIBLE], pred)
    print(f"=== {nom} (entraînement {len(train)} lignes, test 2021 : {len(test)} lignes) ===")
    print("Global     " + "  ".join(f"{k} {v:.3f}" for k, v in scores.items()))
    for type_dechet, g in test.assign(pred=pred).groupby("type_dechet"):
        print(f"{type_dechet:10s} " + "  ".join(f"{k} {v:.3f}" for k, v in _scores(g[CIBLE], g["pred"]).items()))

    # Tableau comparatif commun à tous les algos (+ la référence sans IA)
    fichier = RESULTATS / "comparaison.csv"
    comparaison = pd.read_csv(fichier, index_col=0) if fichier.exists() else pd.DataFrame()
    comparaison.loc["Référence sans IA (≥ 60 %)", list(scores)] = list(
        _scores(test[CIBLE], (test["remplissage"] >= 60).astype(int)).values())
    comparaison.loc[nom, list(scores)] = list(scores.values())
    comparaison = comparaison.astype(float).round(3).sort_values("F1", ascending=False)
    comparaison.to_csv(fichier)
    print("\n=== Comparaison de tous les algos testés (resultats/comparaison.csv) ===")
    print(comparaison.to_string())

    # Figures : matrice de confusion (+ importance des variables si le modèle la fournit)
    importance = getattr(modele, "feature_importances_", None)
    fig, axes = plt.subplots(1, 2 if importance is not None else 1, figsize=(12 if importance is not None else 6, 4.5))
    ax = axes[0] if importance is not None else axes
    ConfusionMatrixDisplay.from_predictions(test[CIBLE], pred, display_labels=["pas à collecter", "à collecter"],
                                            cmap="Blues", ax=ax, colorbar=False)
    ax.set(title=f"Matrice de confusion - {nom} (2021)", xlabel="Prédiction", ylabel="Réalité")
    if importance is not None:
        imp = pd.Series(importance, index=VARIABLES).sort_values()
        imp.plot.barh(ax=axes[1], color="#2a7ab9", title="Importance des variables")
        print("\nImportance des variables :", imp.sort_values(ascending=False).round(3).to_dict())
    fig.tight_layout()
    nom_fichier = nom.lower().replace(" ", "_")
    fig.savefig(RESULTATS / f"{nom_fichier}.png", dpi=150)

    # Modèle sauvegardé -> utilisé automatiquement par 03_simulation_tournees.py
    joblib.dump({"nom": nom, "modele": modele}, RESULTATS / f"{nom_fichier}.joblib")
    print(f"\nFigure et modèle enregistrés dans {RESULTATS}")
