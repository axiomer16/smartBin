"""Étape 5 (partie capteurs) : ce que nous ont appris les poubelles connectées de Wyndham (2018-2021).

Première version du projet : « cette poubelle sera-t-elle pleine demain ? » (Random Forest). Ce script
refait l'évaluation correctement et montre pourquoi on est passé à Cap Atlantique :
  1. le RF au seuil 0,5 ne fait pas mieux qu'une règle sans IA « >= 40 % » -> comparer sur la COURBE ;
  2. validation walk-forward + réglage ; nouvelles variables ; gradient boosting ;
  3. COVID : les données couvrent 2 confinements de Melbourne (et non « avant le COVID ») ;
  4. décision par les coûts (débordement vs visite inutile) au lieu de « rappel vs précision » ;
  5. simulation : il manquait la référence « capteur seul » et le dépôt au centre gonflait le gain en km ;
  6. distances : vol d'oiseau vs « blocs » (Manhattan) vs vraie route (OSRM, si OSRM_URL est défini).
Usage : python 05_wyndham_capteurs.py   (figure : resultats/wyndham_precision_rappel.png)
"""
import itertools
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, f1_score, precision_recall_curve, precision_score,
                             recall_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from commun import COULEURS, DATA, ENCRE, ENCRE2, FOND, RESULTATS, style
from distances import haversine_m, matrices

RNG = 42
VARS = ["remplissage", "remplissage_j1", "remplissage_j2", "jours_depuis_vidage", "seuil", "jour_semaine",
        "mois", "recyclage", "point_cook"]
VARS_PLUS = VARS + ["vitesse", "hausse_moy_7j", "jumeau", "jumeau_vitesse"]
CIBLE = "a_collecter_demain"


def titre(t):
    print("\n" + "=" * 90 + f"\n{t}\n" + "=" * 90)


def charger(f):
    d = pd.read_csv(DATA / f, parse_dates=["date"])
    d["recyclage"] = (d["type_dechet"] == "recyclage").astype(int)
    d["point_cook"] = (d["quartier"] == "Point Cook").astype(int)
    return d


def regle(d, ecart):
    """Sans IA : à collecter si remplissage >= seuil de la poubelle - ecart (relatif au seuil !)."""
    return (d["remplissage"] >= d["seuil"] - ecart).astype(int)


def points(y, pred):
    return dict(précision=precision_score(y, pred, zero_division=0), rappel=recall_score(y, pred), F1=f1_score(y, pred))


def rf_projet():
    return RandomForestClassifier(n_estimators=200, max_depth=8, class_weight="balanced", random_state=RNG, n_jobs=-1)


def gb():
    return HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=300, random_state=RNG)


jour = charger("wyndham_journalier.csv")
df = charger("wyndham.csv")
train, test = df[df.date < "2021-01-01"], df[df.date >= "2021-01-01"]
y = test[CIBLE].values

# ----------------------------------------------------------------------------------------------
titre("1. Le RF de la première version vs une règle sans IA (test 2021)")
p_rf = rf_projet().fit(train[VARS], train[CIBLE]).predict_proba(test[VARS])[:, 1]
p_gb = gb().fit(train[VARS_PLUS], train[CIBLE]).predict_proba(test[VARS_PLUS])[:, 1]
p_lr = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000)).fit(
    train[VARS], train[CIBLE]).predict_proba(test[VARS])[:, 1]
s_rf, s20, s40 = points(y, p_rf >= 0.5), points(y, regle(test, 20)), points(y, regle(test, 40))
for nom, s in [("RF, seuil 0,5 (1re version)", s_rf), ("Règle >= seuil-20 (≈ 60 %)", s20),
               ("Règle >= seuil-40 (≈ 40 %)", s40)]:
    print(f"  {nom:30s} " + "  ".join(f"{k} {v:.3f}" for k, v in s.items()))
print("-> le RF n'est qu'un autre point de la courbe : la règle « >= 40 % » fait pareil sans IA.")
pr, rc, _ = precision_recall_curve(y, p_rf)
print(f"À rappel égal à la règle 60 % ({s20['rappel']:.2f}) : précision RF {pr[rc >= s20['rappel']].max():.3f} "
      f"vs règle {s20['précision']:.3f}")
print(f"PR-AUC : régression logistique {average_precision_score(y, p_lr):.3f} | RF {average_precision_score(y, p_rf):.3f} | gradient boosting + nouvelles variables "
      f"{average_precision_score(y, p_gb):.3f} | hasard {y.mean():.3f}")

fig, ax = plt.subplots(figsize=(8, 5.2), facecolor=FOND)
style(ax)
for nom, p, c in [("Random Forest (1re version)", p_rf, COULEURS[0]),
                  ("Gradient boosting + nouvelles variables", p_gb, COULEURS[1])]:
    pr_, rc_, _ = precision_recall_curve(y, p)
    ax.plot(rc_, pr_, color=c, lw=2, label=f"{nom} (PR-AUC {average_precision_score(y, p):.2f})")
ax.plot(s_rf["rappel"], s_rf["précision"], "o", ms=9, color=COULEURS[0], mec=FOND, mew=2, zorder=5)
fleche = dict(arrowstyle="-", color=ENCRE2, lw=0.8)
ax.annotate("RF au seuil 0,5\n(chiffre de la 1re version)", (s_rf["rappel"], s_rf["précision"]), xytext=(0.40, 0.25),
            fontsize=9, color=ENCRE2, arrowprops=fleche)
for lab, s, pos in [("règle « ≥ 60 % »", s20, (0.17, 0.40)), ("règle « ≥ 40 % » : même score\nque le RF, sans IA", s40,
                                                               (0.47, 0.025))]:
    ax.plot(s["rappel"], s["précision"], "s", ms=9, color=ENCRE, mec=FOND, mew=2, zorder=5)
    ax.annotate(lab, (s["rappel"], s["précision"]), xytext=pos, fontsize=9, color=ENCRE, arrowprops=fleche)
ax.axhline(y.mean(), color=ENCRE2, lw=1, ls=(0, (4, 3)))
ax.set(xlabel="Rappel (poubelles pleines anticipées)", ylabel="Précision (visites utiles)", xlim=(0, 1), ylim=(0, 1),
       title="Wyndham, test 2021 : on compare des courbes, pas des points")
ax.legend(loc="upper right", fontsize=8.5, frameon=False)
fig.tight_layout()
fig.savefig(RESULTATS / "wyndham_precision_rappel.png", dpi=150, facecolor=FOND)

# ----------------------------------------------------------------------------------------------
titre("2. Validation walk-forward (4 semestres) et réglage du RF")
plis = [("2019-01-01", "2019-07-01"), ("2019-07-01", "2020-01-01"), ("2020-01-01", "2020-07-01"), ("2020-07-01", "2021-01-01")]
for debut, fin in plis:
    tr, va = df[df.date < debut], df[(df.date >= debut) & (df.date < fin)]
    p = rf_projet().fit(tr[VARS], tr[CIBLE]).predict_proba(va[VARS])[:, 1]
    print(f"  {debut[:7]} -> {fin[:7]} : PR-AUC RF {average_precision_score(va[CIBLE], p):.3f} "
          f"(positifs {va[CIBLE].mean():.1%})")
grille = []
for prof, feuille in itertools.product([4, 8, 12, None], [1, 10, 50]):
    aps = [average_precision_score(df[(df.date >= d) & (df.date < f)][CIBLE], RandomForestClassifier(
        n_estimators=150, max_depth=prof, min_samples_leaf=feuille, class_weight="balanced", random_state=RNG,
        n_jobs=-1).fit(df[df.date < d][VARS_PLUS], df[df.date < d][CIBLE]).predict_proba(
        df[(df.date >= d) & (df.date < f)][VARS_PLUS])[:, 1]) for d, f in plis]
    grille.append((np.mean(aps), prof, feuille))
ap, prof, feuille = max(grille, key=lambda g: g[0])
p_regle = RandomForestClassifier(n_estimators=300, max_depth=prof, min_samples_leaf=feuille, class_weight="balanced",
                                 random_state=RNG, n_jobs=-1).fit(train[VARS_PLUS], train[CIBLE]).predict_proba(test[VARS_PLUS])[:, 1]
print(f"Meilleur réglage en walk-forward : max_depth={prof}, min_samples_leaf={feuille} -> PR-AUC 2021 "
      f"{average_precision_score(y, p_regle):.3f} (1re version {average_precision_score(y, p_rf):.3f})")

# Figure : l'évolution des modèles sur Wyndham (même test 2021)
etapes = [("Hasard", y.mean()), ("Régression logistique", average_precision_score(y, p_lr)),
          ("Random Forest (1re version)", average_precision_score(y, p_rf)),
          ("Random Forest réglé (walk-forward)", average_precision_score(y, p_regle)),
          ("Gradient Boosting + nouvelles variables", average_precision_score(y, p_gb))]
fig, ax = plt.subplots(figsize=(8, 3.8), facecolor=FOND)
style(ax)
ax.grid(axis="y", visible=False)
noms, vals = zip(*etapes)
barres = ax.barh(noms, vals, color=[ENCRE2] + [COULEURS[0]] * 3 + [COULEURS[1]], height=0.6)
for b, v in zip(barres, vals):
    ax.text(v + 0.005, b.get_y() + b.get_height() / 2, f"{v:.2f}", va="center", fontsize=9, color=ENCRE)
ax.invert_yaxis()
ax.set(xlabel="PR-AUC (plus haut = mieux)", xlim=(0, 0.55),
       title="Wyndham, test 2021 : chaque étape de modélisation")
fig.tight_layout()
fig.savefig(RESULTATS / "wyndham_modeles.png", dpi=150, facecolor=FOND)

# ----------------------------------------------------------------------------------------------
titre("3. COVID : les données couvrent 2 confinements de Melbourne")
for nom, a, b in [("Avant COVID", "2018-06-01", "2020-03-16"), ("Confinement 1", "2020-03-31", "2020-05-13"),
                  ("Entre deux", "2020-05-13", "2020-07-09"), ("Confinement 2", "2020-07-09", "2020-10-28"),
                  ("Après", "2020-10-28", "2021-06-01")]:
    j = jour[(jour.date >= a) & (jour.date < b)]
    d = df[(df.date >= a) & (df.date < b)]
    print(f"  {nom:15s} hausse moyenne/jour {j.vitesse.clip(lower=0).mean():5.2f} pts | "
          f"passent le seuil le lendemain {d[CIBLE].mean():.1%}")

# ----------------------------------------------------------------------------------------------
titre("4. Décider par les coûts : visites inutiles x 1 + poubelles pleines non anticipées x R")
oof, oof_y = [], []
for debut, fin in plis:
    tr, va = df[df.date < debut], df[(df.date >= debut) & (df.date < fin)]
    oof.append(gb().fit(tr[VARS_PLUS], tr[CIBLE]).predict_proba(va[VARS_PLUS])[:, 1])
    oof_y.append(va[CIBLE].values)
oof, oof_y = np.concatenate(oof), np.concatenate(oof_y)
for R in (1, 3, 5, 10, 20):
    seuils = np.unique(oof)
    t = seuils[np.argmin([((oof >= s) & (oof_y == 0)).sum() + R * ((oof < s) & (oof_y == 1)).sum() for s in seuils])]
    cout = lambda pred: int(((pred == 1) & (y == 0)).sum() + R * ((pred == 0) & (y == 1)).sum())
    regles = {e: cout(regle(test, e).values) for e in (20, 40, 60)} | {"jamais": cout(np.zeros_like(y))}
    print(f"  R={R:2d} : meilleure règle sans IA {min(regles.values()):5d} | gradient boosting (seuil réglé en "
          f"validation) {cout((p_gb >= t).astype(int)):5d}")

# ----------------------------------------------------------------------------------------------
titre("5. Simulation 2021 avec les références manquantes (dépôt réaliste à 5 km)")
sim = jour[jour.date >= "2021-01-01"].copy()
sim["pleine"] = sim.remplissage >= sim.seuil
sim["besoin"] = sim.pleine | (sim[CIBLE] == 1)
centres = sim.groupby("quartier")[["lat", "lon"]].mean()
num = (sim.date - sim.date.min()).dt.days
p_sim = rf_projet().fit(train[VARS], train[CIBLE]).predict_proba(sim[VARS])[:, 1]
strategies = {f"Tournée fixe tous les {k} j": (num % k == 0).values for k in (1, 2, 3)}
strategies |= {"Capteur seul (vider les pleines)": sim.pleine.values,
               "Capteur + règle >= seuil-20": (sim.pleine | (regle(sim, 20) == 1)).values,
               "Capteur + RF (1re version)": (sim.pleine | (p_sim >= 0.5)).values}


def ppv_km(depot, pts):
    restants, pos, m = list(pts), depot, 0.0
    while restants:
        s = min(restants, key=lambda p: haversine_m(pos, p))
        m += haversine_m(pos, s)
        restants.remove(s)
        pos = s
    return (m + (haversine_m(pos, depot) if pts else 0)) / 1000


lig = []
for nom, visite in strategies.items():
    sim["v"] = visite
    km = sorties = 0
    for (d, q), g in sim.groupby(["date", "quartier"]):
        a = g[g.v]
        km += ppv_km(tuple(centres.loc[q]), list(zip(a.lat, a.lon)))
        sorties += len(a) > 0
    lig.append({"stratégie": nom, "visites": int(sim.v.sum()), "inutiles": int((sim.v & ~sim.besoin).sum()),
                "pleines non anticipées": int((sim.besoin & ~sim.v).sum()), "sorties camion": sorties,
                "km (dépôt au centre)": round(km), "km (dépôt à 5 km)": round(km + 10 * sorties)})
print(pd.DataFrame(lig).to_string(index=False))

# ----------------------------------------------------------------------------------------------
titre("6. Distances : vol d'oiseau vs « blocs » (Manhattan) vs vraie route")
lieux = jour.groupby(["quartier", "emplacement"])[["lat", "lon"]].mean().reset_index()
for q, g in lieux.groupby("quartier"):
    pts = [tuple(centres.loc[q])] + list(zip(g.lat, g.lon))
    n = len(pts)
    H = np.array([[haversine_m(a, b) for b in pts] for a in pts])
    xy = np.array([((p[1] - pts[0][1]) * 111_320 * math.cos(math.radians(pts[0][0])), (p[0] - pts[0][0]) * 110_540)
                   for p in pts])
    M = np.abs(xy[:, None, :] - xy[None, :, :]).sum(-1)
    R_, _, source = matrices(pts)
    print(f"{q} : {n - 1} emplacements, plus grande distance {H.max():.0f} m ; référence = {source}")
    if not source.startswith("route réelle"):
        print("  (définir OSRM_URL pour comparer à la vraie route)")
        continue
    iu = ~np.eye(n, dtype=bool)
    mape = lambda A: np.mean(np.abs(A[iu] - R_[iu]) / R_[iu])
    print(f"  route / vol d'oiseau : médiane x{np.median(R_[iu] / np.maximum(H[iu], 1)):.1f} ; erreur moyenne : "
          f"vol d'oiseau {mape(H):.0%} | Manhattan {mape(M):.0%}")
    if n <= 13:
        def held_karp(D):
            N = len(D)
            dp = {(1 << (j - 1), j): (D[0][j], 0) for j in range(1, N)}
            for taille in range(2, N):
                for sous in itertools.combinations(range(1, N), taille):
                    m = sum(1 << (k - 1) for k in sous)
                    for j in sous:
                        dp[(m, j)] = min((dp[(m & ~(1 << (j - 1)), k)][0] + D[k][j], k) for k in sous if k != j)
            plein = (1 << (N - 1)) - 1
            _, j = min((dp[(plein, j)][0] + D[j][0], j) for j in range(1, N))
            ordre, m = [], plein
            while j:
                ordre.append(j)
                _, p = dp[(m, j)]
                m &= ~(1 << (j - 1))
                j = p
            return [0] + ordre[::-1] + [0]

        def ppv(D):
            o, rest = [0], set(range(1, len(D)))
            while rest:
                s = min(rest, key=lambda j: D[o[-1]][j])
                o.append(s)
                rest.remove(s)
            return o + [0]
        longueur = lambda o: sum(R_[a][b] for a, b in zip(o, o[1:]))
        res = {"Plus proche voisin + vol d'oiseau (1re version)": ppv(H), "Optimal + vol d'oiseau": held_karp(H),
               "Optimal + Manhattan (blocs)": held_karp(M), "Optimal + vraie route": held_karp(R_)}
        best = min(longueur(o) for o in res.values())
        for lab, o in res.items():
            print(f"  {lab:48s} {longueur(o):5.0f} m de route (+{longueur(o) / best - 1:.0%})")
        if q == "Werribee":
            fig, ax = plt.subplots(figsize=(9.5, 3.6), facecolor=FOND)
            style(ax)
            ax.grid(axis="y", visible=False)
            labs = list(res)
            vals = [longueur(res[k]) for k in labs]
            coul = [COULEURS[2] if "vraie route" in k else COULEURS[3] if "Manhattan" in k else COULEURS[0] for k in labs]
            barres = ax.barh(labs, vals, color=coul, height=0.6)
            for b, v in zip(barres, vals):
                ax.text(v + 20, b.get_y() + b.get_height() / 2, f"{v:.0f} m (+{v / best - 1:.0%})", va="center",
                        fontsize=9, color=ENCRE)
            ax.invert_yaxis()
            ax.set(xlabel="Longueur réelle de la tournée (mètres de route)", xlim=(0, max(vals) * 1.3),
                   title="Werribee : quelle distance pour calculer la tournée ?")
            fig.tight_layout()
            fig.savefig(RESULTATS / "wyndham_distances.png", dpi=150, facecolor=FOND)
print(f"\nFigure : {RESULTATS / 'wyndham_precision_rappel.png'}")
