"""MODÈLE À COPIER pour ajouter un algorithme.

1. Copier ce fichier en algo_<nom>.py (ex. algo_knn.py)
2. Remplacer la ligne `modele = ...` par votre algorithme scikit-learn
3. Lancer : python algo_<nom>.py
   -> vos scores s'ajoutent automatiquement à resultats/comparaison.csv
   -> la simulation des tournées (03_simulation_tournees.py) prend aussi votre modèle

Rien d'autre à créer : données, découpage 2018-2020 / 2021, métriques et figures sont gérés
par commun.py (identiques pour tout le monde, donc comparables).

Exemples de lignes `modele = ...` :
  from sklearn.linear_model import LogisticRegression
  from sklearn.pipeline import make_pipeline
  from sklearn.preprocessing import StandardScaler
  modele = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced"))

  from sklearn.neighbors import KNeighborsClassifier
  modele = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=15))

  from sklearn.tree import DecisionTreeClassifier
  modele = DecisionTreeClassifier(max_depth=6, class_weight="balanced", random_state=42)

(StandardScaler met les variables à la même échelle : nécessaire pour la régression
logistique et le KNN, inutile pour les arbres.)
"""
from sklearn.tree import DecisionTreeClassifier

from commun import evaluer

modele = DecisionTreeClassifier(max_depth=6, class_weight="balanced", random_state=42)  # <- à remplacer

evaluer("Nom de votre algo", modele)  # <- nom affiché dans le tableau comparatif
