"""Gradient Boosting — MODÈLE RETENU.

Des centaines de petits arbres de décision construits l'un après l'autre, chacun corrigeant les
erreurs des précédents. Meilleur résultat en validation walk-forward et sur le test 2024-2026.
(Équivalent plus connu en entreprise : LightGBM, même famille d'algorithme.)
"""
from sklearn.ensemble import HistGradientBoostingRegressor

from commun import evaluer

modele = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=42)

evaluer("Gradient Boosting", modele)
