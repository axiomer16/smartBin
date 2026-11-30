"""Random Forest : prédit si une poubelle sera pleine demain."""
from sklearn.ensemble import RandomForestClassifier

from commun import evaluer

# 200 arbres, profondeur max 8 ; class_weight="balanced" compense les ~15 % de "oui"
modele = RandomForestClassifier(n_estimators=200, max_depth=8, class_weight="balanced", random_state=42)

evaluer("Random Forest", modele)
