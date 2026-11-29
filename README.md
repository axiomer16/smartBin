# Smart Waste — Projet IA/IoT

Solution d'optimisation des tournées de collecte des déchets combinant simulation IoT (Rust), base de données (MariaDB) et prédiction de remplissage (Python).

## Prérequis
- Rust (`cargo`)
- Python 3.10+
- Podman avec un conteneur MariaDB actif

## Démarrage rapide
1. Copier `.env.example` vers `.env` et adapter les identifiants MariaDB.
2. Initialiser la base : `podman exec -i <nom_conteneur> mariadb -u root -p < sql/init.sql`
3. Lancer la CLI : `cargo run -- --help`
