# Smart Waste — Optimisation de collecte des déchets (IA / IoT)

Projet d'école d'ingénieur visant à optimiser les tournées de collecte des déchets urbains grâce à des conteneurs connectés (balances IoT) et à l'intelligence artificielle.

## Architecture technique
- **Application CLI & Backend API** : Rust (`clap`, `sqlx`, `tokio`, framework web pour l'API)
- **Interface Utilisateur Web** : React (consommation de l'API Rust, gestion des rôles et notifications chauffeurs)
- **Base de données** : MariaDB (conteneur Podman)
- **Intelligence Artificielle** : Python (`pandas`, `scikit-learn`, `joblib`) pour la prédiction de remplissage + algorithme d'optimisation de trajet en Rust.

---

## Comptes de test (API / React)

Initialisés automatiquement au démarrage du serveur (`cargo run -- serve --port 8081`) :

| Utilisateur | Mot de passe | Rôle | Camion associé |
| :--- | :--- | :--- | :--- |
| `admin` | `admin123` | `admin` | *(aucun)* |
| `chauffeur1` | `driver123` | `driver` | `CAMION-01` |

> **Note** : Ces identifiants sont destinés uniquement à l'environnement de développement et de démonstration.

---

## Suivi d'avancement du projet

### Activité 1 & 2 : Capteurs IoT & Base de données
- [x] Schéma MariaDB (`containers`, `measurements`, `collections`)
- [x] Initialisation des conteneurs de test (`init-data`)
- [x] Simulateur de mesures IoT (`simulate`)
- [x] Consultation de l'état des conteneurs (`status`)

### Activité 3 : Application & Collecte
- [x] Détection de collecte (chute brutale de poids -> remise à `0%` + enregistrement en BDD via `collect`)
- [x] Développement d'une API REST en Rust pour alimenter le site React
- [x] Gestion des rôles utilisateurs (Admin / Chauffeur) dans l'API
- [x] Consultation de l'historique des collectes (`history`)
- [x] Système de notifications en temps réel pour les chauffeurs connecté via l'interface React

### Activité 4 : Intelligence Artificielle & Optimisation
- [x] Modèle Python de prédiction de remplissage (`ai/train_predict.py`)
- [x] Calcul de trajet optimal selon un seuil de remplissage (`route`)

### Activité 5 : Tests & Clôture
- [ ] Tests unitaires Rust (`cargo test`)
- [ ] Interprétation des métriques IA (MAE, R²) et limites du modèle pour la soutenance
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

# Entraînement du modèle IA (Python)
python ai/train_predict.py

# Lancer l'api
cargo run serve --port 8081

```
