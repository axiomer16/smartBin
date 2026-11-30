"""Étape 3 : combien de passages l'IA permet-elle d'économiser, et à quel prix (débordements) ?

On garde le calendrier actuel de Cap Atlantique et, avant chaque passage prévu, on décide d'y aller
ou d'attendre le passage suivant (règles : voir simulation.py). Comparaison ÉQUITABLE : à économie
égale (5/10/15/20 % de passages sautés), qui provoque le moins de débordements ?
Les seuils sont choisis sur 2023 (validation) puis appliqués une seule fois à 2024-2026 (test).

Prend automatiquement TOUS les modèles entraînés (resultats/*.joblib, créés par les algo_*.py) et écrit
resultats/decision.json (modèle retenu + seuils) utilisé par 04_tournees.py.
"""
import json

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from commun import COULEURS, ENCRE, ENCRE2, FOND, RESULTATS, VARIABLES_SAUT, candidats_saut, charger, decouper, style
from simulation import DEBORDE, courbe, seuil_pour_economie, seuil_pour_risque, simuler_sauts

TOLERANCE = 0.001          # en production : +0,1 point de débordements maximum par rapport à aujourd'hui
SEUIL_OBLIGATOIRE = 3.5    # taux prévu >= 3,5 -> point obligatoire dans la tournée (04_tournees.py)
CIBLES = (0.05, 0.10, 0.15, 0.20)

df = charger()
_, val, test = decouper(df)
va, te = candidats_saut(val), candidats_saut(test)
fichiers = sorted(RESULTATS.glob("*.joblib"))
if not fichiers:
    raise SystemExit("Aucun modèle trouvé : lancer d'abord un algo_*.py")
modeles = {f.name: joblib.load(f) for f in fichiers}

methodes = {f"IA : {s['nom']}": (lambda s: lambda d: s["modele_saut"].predict(d[VARIABLES_SAUT]))(s)
            for s in modeles.values()}
methodes |= {"Sans IA : moyenne du point": lambda d: 2 * d["taux_hist"].values,
             "Sans IA : dernier relevé": lambda d: 2 * d["taux_p1"].values,
             "Oracle (futur connu = limite théorique)": lambda d: (d["taux"] + d["taux_n1"]).values}

base = float(np.mean(te["taux"] > DEBORDE))
annees = (te["date"].max() - te["date"].min()).days / 365.25
print(f"Test 2024-2026 : {len(te)} passages prévus sur {annees:.1f} ans ; débordements actuels {base:.2%} des passages")
print("À ÉCONOMIE ÉGALE : part de passages sautés -> débordements obtenus (moins = mieux)\n")
bruit = np.random.default_rng(42)
tableau, courbes, val_courbes = [], {}, {}
for nom, f in methodes.items():
    sv = f(va) + bruit.uniform(0, 1e-3, len(va))      # départage les ex aequo au hasard
    st = f(te) + bruit.uniform(0, 1e-3, len(te))
    seuils, eco_v, deb_v = courbe(va, sv)
    val_courbes[nom] = (seuils, deb_v, st)
    ligne = {"méthode": nom}
    for c in CIBLES:
        r = simuler_sauts(te["cle"], te["taux"], te["taux_n1"], st, seuil_pour_economie(seuils, eco_v, c))
        ligne[f"~{c:.0%} sautés"] = f"{r['passages économisés']:.1%} -> {r['débordements']:.2%}"
    tableau.append(ligne)
    courbes[nom] = [simuler_sauts(te["cle"], te["taux"], te["taux_n1"], st, seuil_pour_economie(seuils, eco_v, c))
                    for c in np.linspace(0.02, 0.22, 11)]
tableau = pd.DataFrame(tableau)
print(tableau.to_string(index=False))
tableau.to_csv(RESULTATS / "simulation_sauts.csv", index=False)

# Décision pour la production : meilleur modèle (plus petite MAE), seuil réglé sur 2023 avec la tolérance
comp = pd.read_csv(RESULTATS / "comparaison.csv", index_col=0)
ia = [n for n in comp.index if not n.startswith("Sans IA") and f"IA : {n}" in methodes]
meilleur = comp.loc[ia, "MAE"].idxmin()
fichier = next(k for k, s in modeles.items() if s["nom"] == meilleur)
seuils, deb_v, st = val_courbes[f"IA : {meilleur}"]
seuil = seuil_pour_risque(seuils, deb_v, float(np.mean(va["taux"] > DEBORDE)), TOLERANCE)
r = simuler_sauts(te["cle"], te["taux"], te["taux_n1"], st, seuil)
par_an = len(te) / annees
print(f"\nDécision retenue : {meilleur}, sauter si remplissage cumulé prévu <= {seuil:.2f} "
      f"(réglé sur 2023 pour +{100 * TOLERANCE:.1f} point de débordements maximum)")
print(f"Sur 2024-2026 : {r['passages économisés']:.1%} de passages en moins (~{r['passages économisés'] * par_an:.0f}/an), "
      f"débordements {base:.2%} -> {r['débordements']:.2%} (~{(r['débordements'] - base) * par_an:+.0f}/an)")
json.dump({"modele": fichier, "nom": meilleur, "seuil_saut": seuil, "seuil_obligatoire": SEUIL_OBLIGATOIRE,
           "tolerance": TOLERANCE, "test_2024_2026": r | {"débordements actuels": base}},
          open(RESULTATS / "decision.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# Figure : courbes économies / débordements
fig, ax = plt.subplots(figsize=(8.5, 5.2), facecolor=FOND)
style(ax)
i_coul = 0
for nom, pts in courbes.items():
    x = [100 * p["passages économisés"] for p in pts]
    y = [100 * p["débordements"] for p in pts]
    if nom.startswith("Oracle"):
        ax.plot(x, y, color=ENCRE, lw=1.5, ls=(0, (4, 3)), label=nom)
    else:
        ax.plot(x, y, color=COULEURS[i_coul], lw=2, marker="o", ms=4, label=nom)
        i_coul += 1
ax.axhline(100 * base, color=ENCRE2, lw=1)
ax.text(0.99, 100 * base - 0.25, "débordements actuels", fontsize=8, color=ENCRE2, ha="right",
        transform=ax.get_yaxis_transform())
ax.set(xlabel="Passages sautés (%)", ylabel="Débordements (% des passages prévus)",
       title="Test 2024-2026 : à économie égale, l'IA déborde moins")
ax.legend(frameon=False, fontsize=8.5, loc="upper left")
fig.tight_layout()
fig.savefig(RESULTATS / "simulation_sauts.png", dpi=150, facecolor=FOND)
print(f"\nTableau, figure et decision.json enregistrés dans {RESULTATS}")
