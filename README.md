# Smart Waste — Optimisation de collecte des déchets (IA / IoT)

Projet d'école d'ingénieur visant à optimiser les tournées de collecte des déchets urbains grâce à des conteneurs connectés et à l'intelligence artificielle :
1. **l'IA prédit** le remplissage de chaque point de collecte avant le passage du camion ;
2. **un solveur de tournées** répartit les points entre les conducteurs et calcule leurs itinéraires.

**Résultats sur données réelles** (Cap Atlantique, Loire-Atlantique, test 2024-2026) : **−17 % d'erreur** par rapport à la meilleure méthode sans IA, **8 % de passages en moins** (≈ 1 900/an) pour seulement +0,1 point de débordements, et sur une journée test des tournées de **206 km avec 3 conducteurs** (contre 233 km et 15,8 h pour un seul camion avec l'ancienne méthode). Détails : [ia/README.md](ia/README.md) et [NOTES_ORAL.md](NOTES_ORAL.md).

## Le modèle en clair : combien de fois il a raison ?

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

## Notre évolution : comment on en est arrivés là

| # | Ce qu'on a fait | Ce qu'on a appris |
|---|---|---|
| 1 | **Random Forest** sur les capteurs Wyndham + tournée « plus proche voisin » à vol d'oiseau | Résultats prometteurs en apparence (65 % des poubelles pleines anticipées, −29 % de km) |
| 2 | Distance en **blocs (Manhattan)** au lieu du vol d'oiseau | La vraie route est 1,6 à 1,8 fois plus longue que le vol d'oiseau, mais les blocs ne donnent pas de meilleures tournées → on passe à la **vraie route (OSRM)** |
| 3 | **Random Forest + régression logistique**, comparés honnêtement | Une simple règle « ≥ 40 % » faisait aussi bien que notre RF → on compare des **courbes**, et on valide en **walk-forward** |
| 4 | **Gradient Boosting** + nouvelles variables | Meilleur modèle, mais gain limité : les données Wyndham ne permettaient pas mieux |
| 5 | **Changement de dataset** : Cap Atlantique | 380 000 collectes réelles en France, vrais débordements, vraies tournées |
| 6 | Gradient Boosting sur Cap Atlantique | **−17 % d'erreur** par rapport à la meilleure méthode sans IA |
| 7 | Décision « sauter un passage » à risque égal | **8 % de passages en moins** pour +0,1 point de débordements |
| 8 | Tournées multi-conducteurs : k-means puis **OR-Tools** | OR-Tools : 206 km avec 3 conducteurs, contre 217 km (k-means) et 233 km en 15,8 h (1re version) |
| 9 | Industrialisation | 11 tests, intégration continue, dépendances figées, documentation |

### Étape 1 : un Random Forest sur les poubelles connectées de Wyndham
Première question posée à l'IA : « cette poubelle sera-t-elle pleine demain ? ». Les données : 33 poubelles connectées de Wyndham (Australie), une mesure par jour de 2018 à 2021.

Le Random Forest annonçait **65 % des poubelles pleines anticipées**, contre 38 % pour une règle sans IA (« ≥ 60 % »). Les tournées étaient calculées par « plus proche voisin » à vol d'oiseau, avec **−29 % de km** annoncés.

### Étape 2 : la distance en blocs (Manhattan)
En ville, on ne roule pas en ligne droite : on contourne des blocs. On a donc remplacé le vol d'oiseau par la distance de Manhattan, puis comparé les deux à la **vraie distance routière** (OSRM, OpenStreetMap).

Ce qu'on a trouvé :
- l'intuition était bonne : la vraie route est **1,6 à 1,8 fois** plus longue que le vol d'oiseau ;
- mais les blocs ne donnent **pas** de meilleures tournées (+51 % à Werribee, +164 % à Point Cook par rapport à la meilleure tournée) ;
- ce qui marche, c'est la **vraie distance routière**, avec des tournées **19 à 40 % plus courtes** qu'avec l'ancienne méthode.

![Quelle distance pour calculer la tournée ?](ia/resultats/wyndham_distances.png)

### Étape 3 : Random Forest + régression logistique, comparés honnêtement
On a ajouté une régression logistique et tracé les **courbes précision-rappel** au lieu de comparer un seul point. Surprise : une règle sans IA, « ≥ 40 % », obtenait **exactement le même score** que notre Random Forest (précision 0,36, rappel 0,66). Le « 65 % contre 38 % » venait simplement d'un seuil de décision différent.

**Leçon :** on compare toujours à risque égal, ou sur toute la courbe, et contre plusieurs références sans IA.

![Le RF de la 1re version tombe au même endroit qu'une règle simple](ia/resultats/wyndham_precision_rappel.png)

On a aussi mis en place la **validation walk-forward** : on n'entraîne que sur le passé, puis on teste sur la période suivante. Le Random Forest réglé ainsi passe de 0,41 à 0,45 de PR-AUC.

### Étape 4 : « et si le Gradient Boosting était meilleur ? »
Avec de nouvelles variables (vitesse de remplissage, moyenne sur 7 jours, poubelle jumelle), le **Gradient Boosting** devient le meilleur modèle (PR-AUC 0,46, contre 0,40 pour la régression logistique et 0,41 pour le RF).

![Chaque étape de modélisation sur Wyndham](ia/resultats/wyndham_modeles.png)

Mais le gain restait **modeste**. En plus, avec un dépôt réaliste, les −29 % de km tombaient à **−3 %**. Le problème ne venait plus du modèle mais des **données**.

### Étape 5 : changer de dataset
| Limite de Wyndham | Cap Atlantique |
|---|---|
| 33 poubelles | ~490 points, **380 000 collectes** |
| 2018-2021 | **2016 → mars 2026** (avant, pendant et après le COVID) |
| Débordements jamais observés (vidées dès l'alerte) | **Débordements réels** (0,8 % des collectes) |
| 2 zones piétonnes de 200 à 400 m : pas de vraies tournées | **15 communes** sur environ 30 km |
| Australie | **France**, comme notre client |

Et un constat qui justifie tout le projet : **en 2025, 58 % des passages ont trouvé un conteneur à moitié vide ou moins.**

### Étape 6 : le Gradient Boosting sur des données réelles françaises
Nouvelle question : avant chaque passage prévu, **quel remplissage va-t-on trouver ?** Résultat : **−17 % d'erreur** par rapport à la meilleure méthode sans IA (le Random Forest fait −14 %), et la qualité reste stable d'une année à l'autre en walk-forward.

![Gradient Boosting : repérer les points pleins + variables utiles](ia/resultats/gradient_boosting.png)

### Étape 7 : décider à risque égal
L'IA décide quels passages sauter. À économie égale, elle provoque **2 à 3 fois moins de débordements en plus** que les méthodes sans IA. Le seuil retenu donne **8 % de passages en moins** (environ 1 900 par an) pour +0,1 point de débordements.

![Économies contre débordements](ia/resultats/simulation_sauts.png)

### Étape 8 : répartir les points entre les conducteurs
On a d'abord découpé la carte en zones (**k-means**, une zone par conducteur), puis calculé l'itinéraire de chaque zone. **OR-Tools** (Google) fait la répartition et l'itinéraire en même temps, en respectant la durée de la journée et les priorités. Résultat : **206 km au lieu de 217 km**, avec des journées mieux équilibrées. La 1re version (un seul camion, plus proche voisin) faisait 233 km en **15,8 h**, impossible en une journée.

![k-means puis itinéraire contre OR-Tools](ia/resultats/tournees_2025-08-12_verre_kmeans_vs_ortools.png)

![Tournées du 12/08/2025 : points obligatoires, reportés par l'IA, 3 conducteurs](ia/resultats/tournees_2025-08-12_verre.png)

### Étape 9 : rendre le projet solide
- **11 tests** automatiques (`python -m pytest ia/tests`) : pas de fuite du futur, simulation, tournées ;
- **intégration continue** GitHub Actions ;
- dépendances figées ;
- documentation complète : `ia/README.md` et `NOTES_ORAL.md` ;
- stack **100 % gratuite et open source**.

## Architecture technique
- **Application CLI & Backend API** : Rust (`clap`, `sqlx`, `tokio`, framework web pour l'API)
- **Interface Utilisateur Web** : React (consommation de l'API Rust, gestion des rôles et notifications chauffeurs)
- **Base de données** : MariaDB (conteneur Podman)
- **Intelligence Artificielle** : Python (`pandas`, `scikit-learn`) : prédiction du remplissage par **Gradient Boosting**, validation **walk-forward**, comparée à des références sans IA (`ia/`)
- **Optimisation des tournées** : **Google OR-Tools** (solveur VRP : plusieurs conducteurs, durée de journée, points obligatoires / facultatifs) + distances sur la vraie route via **OSRM** (OpenStreetMap, hébergé en local avec Podman)
- **Données ouvertes** : Cap Atlantique (France, 380 000 collectes 2016-2026) et Wyndham (Australie, capteurs 2018-2021)

Stack 100 % gratuite et open source. Données routières © OpenStreetMap contributors (ODbL).

---

## Suivi d'avancement du projet

### Activité 1 & 2 : Capteurs IoT & Base de données
- [x] Schéma MariaDB (`containers`, `measurements`, `collections`)
- [x] Initialisation des conteneurs de test (`init-data`)
- [x] Simulateur de mesures IoT (`simulate`)
- [x] Consultation de l'état des conteneurs (`status`)

### Activité 3 : Application & Collecte
- [x] Détection de collecte (chute brutale de poids -> remise à `0%` + enregistrement en BDD via `collect`)
- [ ] Développement d'une API REST en Rust pour alimenter le site React
- [ ] Gestion des rôles utilisateurs (Admin / Chauffeur) dans l'API
- [ ] Consultation de l'historique des collectes (`history`)
- [ ] Système de notifications en temps réel pour les chauffeurs connecté via l'interface React

### Activité 4 : Intelligence Artificielle & Optimisation
- [x] Premier prototype de prédiction sur les données simulées de la base (`ai/train_predict.py`)
- [x] Calcul de trajet selon un seuil de remplissage, Haversine + plus proche voisin (`route`)
- [x] Préparation des données réelles Cap Atlantique + Wyndham, sans fuite du futur (`ia/01_telecharger.py`, `ia/02_preparer.py`)
- [x] Modèle de prédiction du remplissage **Gradient Boosting**, comparé au Random Forest et à 2 références sans IA (`ia/algo_*.py`)
- [x] Simulation « sauter les passages inutiles » à risque égal + choix du seuil de décision (`ia/03_simulation.py`)
- [x] Tournées multi-conducteurs OR-Tools + OSRM avec priorités, export JSON pour l'API (`ia/04_tournees.py`)
- [x] Analyse de la partie capteurs, pourquoi la 1re version a été revue (`ia/05_wyndham_capteurs.py`)
- [ ] Commande Rust `route` / API : lire `ia/resultats/tournees_<date>_<flux>.json` au lieu du plus proche voisin (format dans `ia/README.md`)

### Activité 5 : Tests & Clôture
- [ ] Tests unitaires Rust (`cargo test`)
- [x] Tests Python de la partie IA (`python -m pytest ia/tests`, 11 tests) + intégration continue GitHub Actions (`.github/workflows/ia.yml`)
- [x] Interprétation des métriques IA (MAE, niveaux justes, PR-AUC, comparaison à risque égal) et limites du modèle pour la soutenance (`NOTES_ORAL.md`)
- [ ] Maquettes d'interface graphique (prévues dans les consignes de présentation)

---

## Utilisation (CLI)

```bash
# Initialiser les conteneurs de test
cargo run -- init-data

# Simuler des relevés de capteurs
cargo run -- simulate --count 10

# Afficher l'état actuel des conteneurs
cargo run -- status

# Calculer le trajet optimal pour les conteneurs >= 70%
cargo run -- route --threshold 70

# Simuler la collecte d'un conteneur par un camion
cargo run -- collect --container CONT-004 --truck CAMION-01

# Premier prototype IA (données simulées de la base)
python ai/train_predict.py
```

## IA et tournées (Python, depuis `ia/`)

```bash
pip install -r requirements.txt
python 01_telecharger.py && python 02_preparer.py   # données (jeux préparés déjà versionnés)
python algo_gradient_boosting.py                     # entraîne et évalue le modèle retenu
python 03_simulation.py                              # économies à risque égal -> resultats/decision.json
python 04_tournees.py --date 2025-08-12 --flux Verre # tournées du jour -> resultats/*.json + carte
python -m pytest tests                               # tests
```

Pour les distances sur la vraie route, définir `OSRM_URL` (serveur OSRM local, voir `ia/README.md`) ; sinon vol d'oiseau × 1,3.
