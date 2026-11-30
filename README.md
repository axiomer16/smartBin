# Smart Waste — Optimisation de collecte des déchets (IA / IoT)

Projet d'école d'ingénieur visant à optimiser les tournées de collecte des déchets urbains grâce à des conteneurs connectés et à l'intelligence artificielle :
1. **l'IA prédit** le remplissage de chaque point de collecte avant le passage du camion ;
2. **un solveur de tournées** répartit les points entre les conducteurs et calcule leurs itinéraires.

**Résultats sur données réelles** (Cap Atlantique, Loire-Atlantique, test 2024-2026) : **−17 % d'erreur** par rapport à la meilleure méthode sans IA, **8 % de passages en moins** (≈ 1 900/an) pour seulement +0,1 point de débordements, et sur une journée test des tournées de **206 km avec 3 conducteurs** (contre 233 km et 15,8 h pour un seul camion avec l'ancienne méthode). Détails : [ia/README.md](ia/README.md) et [NOTES_ORAL.md](NOTES_ORAL.md).

## Le modèle en clair : combien de fois il a raison ?

**Avant : 1re version (Random Forest, capteurs Wyndham)**
- Quand il dit « pleine demain », il a raison **1 fois sur 3** (36 %).
- Il repère **2 poubelles pleines sur 3** (63 %).
- … mais une simple règle « ≥ 40 % », sans IA, fait exactement la même chose.

**Maintenant : version actuelle (Gradient Boosting, Cap Atlantique, test 2024-2026)**
- Il devine le niveau de remplissage exact **1 fois sur 2** (49 %, contre 40 % sans IA), et **à 1 niveau près 94 fois sur 100**.
- Quand il annonce « sera plein », il a raison **1 fois sur 2** et repère **43 % des points pleins**. Sans IA, on n'en repère que **10 %**.
- Quand il décide de **sauter un passage** (≈ 7 à 8 % des passages), c'est **sans débordement environ 99 fois sur 100**. Pour la même économie, la meilleure méthode sans IA provoque **3,4 fois plus** de débordements en plus.

## En images

**1. Avant : la 1re version ne faisait pas mieux qu'une règle simple.** Le Random Forest (point bleu) et la règle « ≥ 40 % » sans IA (carré noir) tombent au même endroit. Il faut comparer des courbes, pas des points.

![Courbe précision-rappel Wyndham](ia/resultats/wyndham_precision_rappel.png)

**2. Maintenant : le Gradient Boosting repère beaucoup mieux les points qui seront pleins** que la meilleure méthode sans IA (PR-AUC 0,44 contre 0,31). La variable la plus utile est le délai depuis le dernier passage.

![Gradient Boosting : précision-rappel et importance des variables](ia/resultats/gradient_boosting.png)

**3. À économie égale, l'IA déborde moins.** Pour un même pourcentage de passages sautés, le Gradient Boosting (en bleu) provoque moins de débordements que les méthodes sans IA. La ligne pointillée (oracle) est la limite théorique.

![Économies contre débordements](ia/resultats/simulation_sauts.png)

**4. Les tournées du 12/08/2025** (verre) : 3 conducteurs, 206 km, au plus 5,8 h chacun. Les points gris sont reportés par l'IA, le point entouré est obligatoire.

![Carte des tournées OR-Tools](ia/resultats/tournees_2025-08-12_verre.png)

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
