"""Simulation « sauter un passage du calendrier actuel » (utilisée par 03_simulation.py et les tests).

Avant chaque passage prévu, on décide : y aller, ou attendre le passage suivant.
Si on saute, le conteneur est vidé au passage suivant avec un remplissage = relevé du passage sauté
+ relevé du passage suivant (données réelles : aucune hypothèse sur la vitesse de remplissage).
Débordement si ce cumul dépasse DEBORDE. Interdit de sauter deux passages de suite.
Les débordements sont comptés par passage PRÉVU (= par unité de temps) : sinon, sauter des passages
ferait mécaniquement monter le taux même sans débordement en plus.
"""
import numpy as np

DEBORDE = 4.5


def simuler_sauts(cles, taux, taux_n1, score, seuil, deborde=DEBORDE):
    """cles/taux/taux_n1/score : séquences triées par (point, date). On saute si score <= seuil.
    Renvoie la part de passages économisés et le taux de débordement (par passage prévu)."""
    cles, taux, taux_n1, score = (np.asarray(x).tolist() for x in (cles, taux, taux_n1, score))
    n = len(taux)
    sautes = debordements = 0
    precedent_saute, cle_prec = False, None
    for i in range(n):
        if cles[i] != cle_prec and precedent_saute:     # saut en fin de série : vidé au passage suivant
            debordements += (taux[i - 1] + taux_n1[i - 1]) > deborde
            precedent_saute = False
        if precedent_saute:                              # passage obligatoire juste après un saut
            debordements += (taux[i] + taux[i - 1]) > deborde
            precedent_saute = False
        elif score[i] <= seuil:
            sautes += 1
            precedent_saute = True
        else:
            debordements += taux[i] > deborde
        cle_prec = cles[i]
    if precedent_saute:
        debordements += (taux[-1] + taux_n1[-1]) > deborde
    return {"passages économisés": sautes / max(n, 1), "débordements": debordements / max(n, 1)}


def courbe(d, score, grille=121, q_max=0.6):
    """Balaye les seuils : renvoie (seuils, part économisée, débordements) sur le jeu d."""
    seuils = np.quantile(score, np.linspace(0, q_max, grille))
    res = [simuler_sauts(d["cle"], d["taux"], d["taux_n1"], score, s) for s in seuils]
    return (seuils, np.array([r["passages économisés"] for r in res]),
            np.array([r["débordements"] for r in res]))


def seuil_pour_economie(seuils, economie, cible):
    """Seuil qui fait sauter environ `cible` (ex. 0,10) des passages."""
    return seuils[int(np.argmin(np.abs(economie - cible)))]


def seuil_pour_risque(seuils, debordements, base, tolerance):
    """Plus grand seuil (= plus d'économies) dont les débordements restent <= base + tolerance."""
    ok = seuils[debordements <= base + tolerance]
    return float(ok.max()) if len(ok) else -np.inf
