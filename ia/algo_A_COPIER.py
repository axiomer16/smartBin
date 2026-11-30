"""MODÈLE À COPIER pour ajouter un algorithme.

1. Copier ce fichier en algo_<nom>.py (ex. algo_knn.py)
2. Remplacer la ligne `modele = ...` par votre algorithme scikit-learn de RÉGRESSION
   (on prédit un taux de remplissage entre 0 et 5)
3. Lancer : python algo_<nom>.py
   -> validation walk-forward + test 2024-2026, scores ajoutés à resultats/comparaison.csv
   -> 03_simulation.py et 04_tournees.py prennent aussi votre modèle

Rien d'autre à créer : données, découpage, métriques et figures sont gérés par commun.py
(identiques pour tout le monde, donc comparables). Pour régler un réglage (ex. n_neighbors),
comparez la colonne « MAE walk-forward », jamais le test.

Exemples de lignes `modele = ...` :
  from sklearn.linear_model import Ridge
  from sklearn.pipeline import make_pipeline
  from sklearn.preprocessing import StandardScaler
  modele = make_pipeline(StandardScaler(), Ridge())

  from sklearn.neighbors import KNeighborsRegressor
  modele = make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=50))

  from sklearn.tree import DecisionTreeRegressor
  modele = DecisionTreeRegressor(max_depth=8, min_samples_leaf=50, random_state=42)

(StandardScaler met les variables à la même échelle : nécessaire pour Ridge et KNN, inutile pour les arbres.)
"""
from sklearn.tree import DecisionTreeRegressor

from commun import evaluer

modele = DecisionTreeRegressor(max_depth=8, min_samples_leaf=50, random_state=42)  # <- à remplacer

evaluer("Nom de votre algo", modele)  # <- nom affiché dans le tableau comparatif
