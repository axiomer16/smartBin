# Partie IA — prédiction du remplissage des poubelles

## Données
**Wyndham Smart Bin Daily Fill level** (Wyndham City Council, Australie, licence CC BY 2.5 AU)
https://data.gov.au/data/dataset/660a87c3-480e-498b-bfc3-ec84dc504b1c

Vraies poubelles connectées (capteur de remplissage) dans 2 quartiers (Werribee, Point Cook),
1 mesure par jour, juin 2018 → mai 2021. 33 poubelles : 16 ordures ménagères (« G ») et
17 recyclage bouteilles/canettes (« R »), installées par paires au même endroit.
On garde les deux types (2× plus de données, même problème de remplissage), avec une colonne
`type_dechet` ; les résultats peuvent être présentés séparément pour les ordures (besoin du client).

## ➜ Ajouter votre algorithme (3 étapes)
1. `pip install -r requirements.txt` (une seule fois)
2. Copier `algo_A_COPIER.py` en `algo_<nom>.py` et remplacer **la ligne `modele = ...`**
   (des exemples prêts à l'emploi sont dans le fichier : régression logistique, KNN, arbre)
3. Lancer `python algo_<nom>.py`, puis `python 03_simulation_tournees.py`

C'est tout : pas besoin de toucher aux données ni à `commun.py`. Tout le monde a ainsi les
mêmes données, le même découpage (entraînement 2018-2020 / test 2021) et les mêmes métriques.
Vos résultats s'ajoutent automatiquement aux tableaux comparatifs :
- `resultats/comparaison.csv` : précision / rappel / F1 de chaque algo (+ référence sans IA)
- `resultats/simulation_2021.csv` : km, visites inutiles, poubelles pleines manquées
- `resultats/<nom>.png` : matrice de confusion de votre algo

## Fichiers
| Fichier | Rôle |
|---|---|
| `01_telecharger.py` | Télécharge la base brute → `data/raw/` (non versionné) — déjà fait, inutile de relancer |
| `02_preparer.py` | Nettoyage → `data/dataset.csv` (entraînement) et `data/journalier.csv` (toutes les poubelles, y compris pleines, pour la simulation) — déjà fait |
| `commun.py` | Code partagé : chargement, découpage, évaluation, sauvegarde |
| `algo_random_forest.py` | Random Forest |
| `algo_A_COPIER.py` | Modèle à copier pour ajouter un algo |
| `03_simulation_tournees.py` | Calcul des tournées + simulation 2021 : tournées fixes vs chaque modèle entraîné |

## Contenu de `data/dataset.csv` (1 ligne = 1 poubelle, 1 jour)
| Colonne | Rôle |
|---|---|
| `date`, `id_bac`, `nom`, `quartier` | identification (non données au modèle) |
| `lat`, `lon` | position GPS de la poubelle (utilisée pour calculer les tournées) |
| `type_dechet` | `ordures` ou `recyclage` (converti en 0/1 par `commun.py`) |
| `seuil` | seuil d'alerte de la poubelle (%) |
| `remplissage_j2`, `remplissage_j1`, `remplissage` | remplissage (%) avant-veille, veille, jour J |
| `jours_depuis_vidage`, `jour_semaine`, `mois` | variables de contexte |
| **`remplissage_demain`** | cible régression : remplissage à J+1 (%) |
| **`a_collecter_demain`** | cible classification : 1 si J+1 ≥ seuil (≈ 15 % des lignes) |

## Nettoyage effectué
- 768 doublons (même poubelle, même jour) supprimés ;
- échelle 0-10 convertie en % ;
- on ne garde que les jours où J-2…J+1 sont consécutifs (trous dans les données) ;
- on ne garde que les poubelles **pas encore pleines** (remplissage < seuil) : une poubelle pleine
  se collecte sans IA, et Wyndham la vidait dès l'alerte (biais de leur politique de collecte).

Résultat : 24 646 lignes, 33 poubelles (11 648 ordures, 12 998 recyclage).

## Choix d'évaluation (gérés par `commun.py`)
Découpage **dans le temps** (train = 2018-2020, test = 2021), pas au hasard : sinon le modèle
« voit le futur ». Classes déséquilibrées (15 % de 1) → précision / rappel / F1, pas l'accuracy.
Le **rappel** est prioritaire : rater une poubelle pleine = débordement.

## Limites connues
- mesure par paliers de 20 %, 1 seule mesure par jour ;
- 33 poubelles seulement, dont la moitié en recyclage (le client ne collecte que les ordures) ; certains capteurs restent bloqués longtemps (`jours_depuis_vidage` jusqu'à 197).
