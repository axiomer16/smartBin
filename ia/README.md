# Partie IA : prédire le remplissage, puis optimiser les tournées

La chaîne tient en deux étapes :

1. **Prédiction (apprentissage automatique).** Avant chaque passage prévu d'un camion, un modèle
   **Gradient Boosting** prédit le remplissage du point d'apport. Selon la prédiction, le passage est
   reporté (le point peut attendre), marqué obligatoire (il sera plein) ou laissé à faire.
2. **Tournées (optimisation, pas d'apprentissage).** Le solveur VRP **Google OR-Tools** répartit les
   points entre les conducteurs et calcule leurs itinéraires, sur la vraie route (OSRM). Il respecte la
   durée de la journée et les priorités.

Tout le code est open source et gratuit : scikit-learn, OR-Tools (Apache 2.0) et OSRM (BSD). Les cartes
viennent d'OpenStreetMap (ODbL, à citer) et les données de licences ouvertes.

## Résultats (test 2024-2026, jamais utilisé pour régler quoi que ce soit)

| | Sans IA (meilleure référence) | Gradient Boosting | Gain |
|---|---|---|---|
| Erreur sur le remplissage (MAE, échelle 0-5) | 0,712 | **0,592** | **−17 %** |
| Niveau exact deviné | 40 % | **49 %** | |
| Niveau deviné à 1 près | 90 % | **94 %** | |
| Repérer les points qui seront pleins (PR-AUC) | 0,313 | **0,441** | **+41 %** |
| Débordements quand on saute ~7 % des passages | 1,12 % | **0,92 %** | 3× moins de débordements *en plus* |
| Débordements quand on saute ~12 % des passages | 1,77 % | **1,28 %** | 2× moins de débordements *en plus* |

Aujourd'hui, 0,85 % des passages trouvent un conteneur qui déborde.

### Le modèle en clair : combien de fois il a raison ?

**Avant : 1re version (Random Forest, capteurs Wyndham)**
- Quand il dit « pleine demain », il a raison **1 fois sur 3** (36 %) et repère **2 poubelles pleines sur 3** (63 %).
- Une simple règle « ≥ 40 % », sans IA : **36 %** et **66 %**.
- Mêmes chiffres des deux côtés : **l'IA n'apportait rien**.

**Maintenant : version actuelle (Gradient Boosting, Cap Atlantique, test 2024-2026)**
- Il devine le niveau de remplissage exact **1 fois sur 2** (49 %, contre 40 % sans IA), et **à 1 niveau près 94 fois sur 100**.
- Quand il annonce « sera plein », il a raison **45 %** du temps (sans IA : 40 %) et repère **43 % des points pleins** (sans IA : 10 %) : **meilleur sur les deux chiffres à la fois**, là où le Random Forest gagnait sur l'un et perdait sur l'autre.
- Quand il décide de **sauter un passage** (≈ 7 à 8 % des passages), c'est **sans débordement environ 99 fois sur 100**. Pour la même économie, la meilleure méthode sans IA provoque **3,4 fois plus** de débordements en plus.

> **Pourquoi la méthode sans IA était si forte avant et si faible maintenant ?** Ce n'est pas la même.
> À Wyndham, un capteur mesure le remplissage **chaque jour** : « déjà à 40 % aujourd'hui » suffit presque à
> prédire demain. À Cap Atlantique, on ne connaît le remplissage qu'au **dernier passage**, parfois plusieurs
> jours avant : une règle simple ne suit plus, et le modèle apporte vraiment quelque chose.

**Décision retenue** ([resultats/decision.json](resultats/decision.json)) : sauter un passage si le
remplissage cumulé prévu jusqu'au passage suivant est ≤ 2,72. Le seuil est réglé sur 2023 pour ajouter
au plus 0,1 point de débordements. Sur 2024-2026, cela donne :
- **8 % de passages en moins**, soit environ 1 900 par an ;
- des débordements qui passent de 0,85 % à 0,96 %, soit environ 27 de plus par an.

Un « oracle » qui connaîtrait le futur pourrait supprimer 20 % des passages sans débordement en plus.
C'est la limite théorique.

**Tournées du 12/08/2025** (verre, 81 points localisés, vraie route OSRM, journées de 7 h) :

| Méthode | Points | Conducteurs | km | Journée max |
|---|---|---|---|---|
| Ancienne méthode : 1 camion, plus proche voisin | 81 | 1 | 233 | **15,8 h (impossible)** |
| Sans IA, OR-Tools | 81 | 3 | 213 | 5,6 h |
| IA + k-means puis itinéraire | 77 | 3 | 217 | 5,8 h |
| **IA + OR-Tools avec priorités (retenu)** | 77 | 3 | **206** | 5,8 h |

Avec un seul conducteur de moins, OR-Tools tient les 7 h en laissant 3 points peu remplis
(1,6/5 prévu en moyenne). Le découpage k-means, lui, dépasse : 8,0 h.

## En images

**1. Avant : la 1re version ne faisait pas mieux qu'une règle simple.** Le Random Forest (point bleu) et la règle « ≥ 40 % » sans IA (carré noir) tombent au même endroit. Il faut comparer des courbes, pas des points.

![Courbe précision-rappel Wyndham](resultats/wyndham_precision_rappel.png)

**2. Maintenant : le Gradient Boosting repère beaucoup mieux les points qui seront pleins** que la meilleure méthode sans IA (PR-AUC 0,44 contre 0,31). La variable la plus utile est le délai depuis le dernier passage.

![Gradient Boosting : précision-rappel et importance des variables](resultats/gradient_boosting.png)

**3. À économie égale, l'IA déborde moins.** Pour un même pourcentage de passages sautés, le Gradient Boosting (en bleu) provoque moins de débordements que les méthodes sans IA. La ligne pointillée (oracle) est la limite théorique.

![Économies contre débordements](resultats/simulation_sauts.png)

**4. Les tournées du 12/08/2025** (verre) : 3 conducteurs, 206 km, au plus 5,8 h chacun. Les points gris sont reportés par l'IA, le point entouré est obligatoire.

![Carte des tournées OR-Tools](resultats/tournees_2025-08-12_verre.png)

**5. k-means puis itinéraire contre OR-Tools** : 217 km contre 206 km, avec les mêmes points et les mêmes conducteurs.

![k-means contre OR-Tools](resultats/tournees_2025-08-12_verre_kmeans_vs_ortools.png)

Toute l'évolution du projet, étape par étape, est racontée dans le [README principal](../README.md).

## Installation et exécution

```
pip install -r requirements.txt
python 01_telecharger.py          # ~60 Mo -> data/raw/ (non versionné)
python 02_preparer.py             # -> data/cap_atlantique.csv.gz, data/wyndham*.csv (déjà fournis)
python algo_gradient_boosting.py  # modèle retenu (+ algo_random_forest.py pour comparer)
python 03_simulation.py           # économies à risque égal -> resultats/decision.json
python 04_tournees.py --date 2025-08-12 --flux Verre      # tournées du jour -> JSON + carte
python 05_wyndham_capteurs.py     # partie capteurs (Wyndham) : analyse de la 1re version
python -m pytest tests            # 11 tests
```

Pour les distances sur la vraie route, il faut un serveur OSRM :
```
set OSRM_URL=http://localhost:5000                   # (PowerShell : $env:OSRM_URL="http://localhost:5000")
```
Sans `OSRM_URL`, le calcul utilise le vol d'oiseau × 1,3 et le signale. Le serveur public
`https://router.project-osrm.org` peut servir pour un test ponctuel, mais il est interdit pour une vraie
application.

**Héberger OSRM gratuitement (Podman, déjà utilisé pour MariaDB) :**
```
mkdir osrm && cd osrm
curl -O https://download.geofabrik.de/europe/france/pays-de-la-loire-latest.osm.pbf
podman run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-extract -p /opt/car.lua /data/pays-de-la-loire-latest.osm.pbf
podman run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-partition /data/pays-de-la-loire-latest.osrm
podman run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-customize /data/pays-de-la-loire-latest.osrm
podman run -t -p 5000:5000 -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-routed --algorithm mld /data/pays-de-la-loire-latest.osrm
```

## Ajouter votre algorithme (3 étapes)
1. Copier `algo_A_COPIER.py` en `algo_<nom>.py` et remplacer **la ligne `modele = ...`**. Le fichier
   contient des exemples de régression : Ridge, KNN, arbre.
2. Lancer `python algo_<nom>.py`, puis `python 03_simulation.py`.
3. Comparer la colonne **« MAE walk-forward »** de `resultats/comparaison.csv` pour choisir un réglage.
   Le test 2024-2026 ne sert qu'au bilan final.

## Données
| Jeu | Rôle | Contenu |
|---|---|---|
| **Cap Atlantique** (Loire-Atlantique), Licence Ouverte 2.0 | IA + tournées | 380 633 collectes 2016 → 03/2026, 15 communes, ~490 points d'apport, 6 flux. Remplissage relevé à chaque collecte (0 vide, 1 ≈ ¼, 2 ≈ ½, 3 ≈ ¾, 4 plein, 5 débordant) + tonnage. GPS de 300 sites (80 % des passages récents localisés) |
| **Wyndham** (Melbourne), CC BY 2.5 AU | Partie capteurs | 33 poubelles connectées, 1 mesure / jour, 2018 → 2021 |

`data/cap_atlantique.csv.gz` contient une ligne par passage d'un camion à un point, pour un flux donné :
- **variables, connues avant le passage :** relevés et délais des 3 passages précédents, vitesse de
  remplissage (dernière, moyenne des 5 dernières, historique), remplissage moyen du point, tonnage par jour
  au passage précédent, nombre de conteneurs, flux, commune, délai depuis le dernier passage, mois,
  semaine, jour ;
- **cible :** `taux`, le remplissage relevé ;
- **simulation uniquement, jamais en variable :** `taux_n1` et `delta_n1`, le relevé et le délai du
  passage suivant.

## Choix d'évaluation (gérés par `commun.py`)
- **Validation walk-forward.** Pour chaque année de 2020 à 2023, le modèle n'apprend que sur les années
  d'avant puis est testé sur l'année. Il ne voit jamais le futur. Un k-fold aléatoire tricherait.
- **Modèle final** entraîné sur 2016-2022. 2023 sert à régler les seuils de décision, et 2024-2026 est le
  test final, regardé une seule fois.
- **Toujours une référence sans IA** : le dernier relevé et la moyenne du point.
- **Comparaison à économie égale, jamais sur un seul point.** On compare les débordements à part de
  passages sautés identique, comme on compare précision et rappel sur une courbe.
- **Importance des variables par permutation.** L'importance « par impureté » des arbres est biaisée.

## Fichiers
| Fichier | Rôle |
|---|---|
| `01_telecharger.py`, `02_preparer.py` | Données brutes → jeux de travail (sans fuite du futur) |
| `commun.py` | Protocole commun : découpage, walk-forward, références, métriques, sauvegarde |
| `algo_gradient_boosting.py` | **Modèle retenu** |
| `algo_random_forest.py`, `algo_A_COPIER.py` | Comparaison / modèle pour ajouter un algo |
| `simulation.py`, `03_simulation.py` | « Sauter un passage » : économies vs débordements, choix du seuil |
| `distances.py` | Matrices distance/durée (OSRM avec cache, sinon vol d'oiseau × 1,3) |
| `tournees.py`, `04_tournees.py` | OR-Tools VRP avec priorités + comparaisons, export JSON pour l'API |
| `05_wyndham_capteurs.py` | Partie capteurs : l'analyse qui a mené aux changements |
| `tests/` | Tests pytest (simulation, VRP, absence de fuite, découpage) |

## Format de sortie pour l'API Rust / le site React
`resultats/tournees_<date>_<flux>.json` :
```json
{"date": "2025-08-12", "flux": "Verre", "depot": {"lat": 47.33, "lon": -2.43}, "modele": "Gradient Boosting",
 "conducteurs": [{"conducteur": 1, "km": 95.5, "heures": 5.8,
                  "arrets": [{"ordre": 1, "commune": "...", "adresse": "...", "lat": 47.38, "lon": -2.51,
                              "conteneurs": 3, "remplissage_prevu": 3.47, "niveau_prevu": "~3/4", "statut": "à faire"}]}],
 "reportes_par_ia": [...], "laisses_faute_de_temps": [...]}
```
L'API Rust peut servir ce fichier tel quel, ou l'insérer en base. Le site React affiche alors à chaque
conducteur ses arrêts dans l'ordre.

## Limites (à dire honnêtement)
- Le remplissage de Cap Atlantique est un relevé, probablement visuel, fait une fois par collecte : ce
  n'est pas un capteur quotidien. Les points de collecte de 25 % des lignes n'ont pas de flux renseigné, et
  20 % des passages récents n'ont pas de GPS.
- La simulation suppose que le remplissage s'additionne d'un passage à l'autre et que les usagers se
  comportent de la même façon quand on saute un passage.
- Tournées : le dépôt est supposé à Guérande (position réelle inconnue), on compte 6 min par conteneur, et
  OSRM utilise un profil voiture (il n'existe pas de profil camion). Une seule journée a été évaluée en
  détail.
- OR-Tools donne des solutions très proches de l'optimum, mais sans le prouver (recherche locale guidée,
  limitée dans le temps).
