"""Random Forest : des arbres indépendants qui votent (moyenne). Gardé pour la comparaison."""
from sklearn.ensemble import RandomForestRegressor

from commun import evaluer

modele = RandomForestRegressor(n_estimators=100, max_depth=12, min_samples_leaf=10, n_jobs=-1, random_state=42)

evaluer("Random Forest", modele)
