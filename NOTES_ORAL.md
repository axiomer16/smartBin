# Notes pour l'oral — Smart Waste

> Journal des choix et difficultés, à compléter au fil du projet.
> Rappel des consignes : montrer **la démarche** (choix, difficultés, solutions), pas seulement le résultat.

---

## 1. Base de données (Partie IoT — « trouver et justifier une base en ligne »)

### Base retenue
**Wyndham Smart Bin Daily Fill level** — Wyndham City Council (banlieue de Melbourne, Australie)
- Lien : https://data.gov.au/data/dataset/660a87c3-480e-498b-bfc3-ec84dc504b1c — licence CC BY 2.5 AU
- Inventaire des poubelles (adresses, type, seuil) : https://data.gov.au/data/en/dataset/wyndham-city-smart-bins
- Poubelles **Bigbelly** (poubelles solaires à compaction, capteur de remplissage, alerte au personnel)
- 31 427 mesures brutes, **33 poubelles**, **1 mesure/jour**, **juin 2018 → mai 2021** (~3 ans)
- Par mesure : remplissage (0–10 → 0–100 %), statut (`NOT_READY` / `FULLNESS` / `ALERT`),
  seuil d'alerte (80 % presque partout), coordonnées GPS, date
- 2 quartiers : **Werribee** et **Point Cook**

### Pourquoi elle est pertinente
- Vraies données de poubelles connectées en ville → exactement le cas de notre client
- Plusieurs quartiers → « variations entre quartiers » évoquées par le client
- Historique long → on voit les cycles remplissage → alerte → vidage
- GPS → utilisable pour la carte de l'appli et pour le calcul de tournée
- Seuil + statut d'alerte → correspond à notre logique « déclencher une collecte »

### Alternatives étudiées et écartées
| Base | Pourquoi écartée |
|---|---|
| Mildura (Australie) — capteurs ultrasons, mesure horaire, 2021-2023 | Seulement 7 capteurs ; valeurs aberrantes (9999) ; profondeur des bacs inconnue |
| Netvox R718X (Melbourne) | Fiche existante mais données retirées du portail |
| Dataset synthétique Dhaka (Mendeley, 10 M lignes) | Données **simulées**, coordonnées fictives → peu défendable |
| COMPOSITION (Zenodo, projet UE 2019) | Quelques bacs, 1-2 mois seulement |
| data.gouv.fr (France) | Tonnages / inventaires de conteneurs, pas de remplissage par capteur |

---

## 2. Choix et difficultés rencontrées (à raconter !)

1. **Pas de données réelles de poids.** Notre archi du TP3 prévoyait des balances, mais aucune
   base publique réelle ne mesure le poids des conteneurs : les vraies poubelles connectées
   mesurent le **niveau de remplissage** (ultrasons). → On adapte l'archi IoT à un **capteur
   ultrasons** (moins cher → cohérent avec le budget limité). Le poids reste une évolution possible.

2. **L'IA ne calcule pas le chemin le plus court.** Au TP3 on voulait « entraîner l'IA à trouver
   le plus court chemin » : aucune base ne permet ça et ce n'est pas de l'apprentissage, c'est de
   l'**optimisation** (problème de tournées de véhicules, ex. OR-Tools). → Rôles séparés :
   - **IA** = prédire quelles poubelles seront pleines demain
   - **Algorithme d'optimisation** = calculer la tournée avec les poubelles retenues

3. **Ordures ET recyclage.** La base contient 16 poubelles « G » (ordures) et 17 « R »
   (recyclage bouteilles/canettes), installées par paires. Le client ne collecte que les ordures,
   mais on **garde les deux** (2× plus de données, même problème de remplissage ; le recyclage
   se remplit un peu plus lentement : 23 % en moyenne contre 31 %) avec une colonne `type_dechet`.
   On pourra présenter les résultats séparément pour les ordures.

4. **Biais dû à la politique de collecte de Wyndham.** Ils vidaient une poubelle dès l'alerte
   (73 % des poubelles pleines sont vides le lendemain). Donc « pleine aujourd'hui » → « vide
   demain » dans les données : le modèle apprendrait la politique de Wyndham, pas le remplissage.
   → On ne garde que les poubelles **pas encore pleines** : une poubelle pleine se collecte sans IA
   (le capteur suffit), l'IA sert à **anticiper** celles qui le seront demain.
   Pas d'IA chez Wyndham : décision par simple règle de seuil → aucun « mauvais entraînement » hérité.

### Nettoyage effectué (« préparer et prétraiter les données »)
- Conversion GeoJSON → tableau ; échelle 0–10 → %
- 768 doublons (même poubelle, même jour) supprimés
- Jours manquants : on ne garde que les lignes où J-2, J-1, J, J+1 sont consécutifs
- Filtre « pas encore pleine » (point 4)
- Variables créées : remplissage veille / avant-veille, jours depuis le dernier vidage,
  jour de la semaine, mois, quartier, type de déchet
- **Résultat : 24 646 lignes, 33 poubelles, 14,6 % « à collecter demain »**

### Limites de la base (à dire honnêtement)
- Mesure par paliers de 20 %, une seule fois par jour
- 33 poubelles seulement, sur 2 quartiers, en Australie (pas notre ville)
- La moitié est du recyclage alors que le client ne collecte que les ordures
- Capteurs parfois bloqués (une poubelle jamais à 0 % pendant 197 jours)
- On n'observe jamais un débordement réel (vidage dès l'alerte)

---

## 3. Partie IA (en cours)

### Lien avec la charte de projet (≈ cahier des charges)
La charte demande explicitement d'**optimiser les tournées** (objectifs, périmètre, livrable
« dispositif d'optimisation des tournées de collecte » ; TP3 : choix d'un camion + d'un trajet).
Une simple classification n'y répond qu'à moitié → solution en **chaîne de 2 étapes** :

1. **IA entraînée** : prédire les poubelles à collecter demain (classification ci-dessous).
   C'est la seule partie « entraînable » : les consignes imposent d'entraîner un modèle sur des
   données, et il n'existe pas de base de trajets pour apprendre un itinéraire.
2. **Calcul de tournée (optimisation, non entraîné)** : à partir des coordonnées GPS des
   poubelles retenues, un camion par quartier, heuristique simple « aller à la poubelle la plus
   proche » depuis le dépôt.

La charte le dit elle-même : « l'optimisation des tournées dépend de la disponibilité
d'informations fiables sur l'état des conteneurs » → l'IA fournit cette information.

⚠️ Changement par rapport au TP3 (qui parlait d'« entraîner l'IA à trouver le chemin le plus
court ») → à expliquer aux autres sous-groupes et à l'oral (c'est une évolution justifiée).

### Démonstration finale prévue : simulation sur l'année 2021
| Indicateur | Tournée fixe (actuel) | Notre solution | Critère de la charte |
|---|---|---|---|
| Km parcourus | toutes les poubelles chaque jour | poubelles prédites | « optimiser les tournées » |
| Passages inutiles | | | « les déplacements inutiles diminuent » |
| Poubelles pleines manquées | | | « les débordements deviennent moins fréquents » |

### Problème posé à l'IA
Classification : **« cette poubelle sera-t-elle pleine demain ? »** (`a_collecter_demain`, 0/1)

### Protocole commun aux 3 sous-groupes (pour comparer équitablement)
- Découpage **dans le temps** : entraînement 2018-2020, test 2021 (sinon le modèle voit le futur)
- Métriques : précision, **rappel** (prioritaire : rater une poubelle pleine = débordement,
  alors qu'un passage inutile = juste du carburant), F1, matrice de confusion
- Pas l'accuracy seule : classes déséquilibrées (~15 % de « oui »)
- **Référence sans IA** : règle « pleine demain si remplissage ≥ 60 % aujourd'hui »
  → l'IA doit faire mieux, sinon elle ne sert à rien

### Algorithmes candidats (répartition à décider en groupe)
| Algorithme | Intérêt |
|---|---|
| Régression logistique | Le plus simple, facile à expliquer |
| Random Forest | Candidat favori : performant, peu de réglages, importance des variables |
| KNN ou arbre de décision | Autre famille, pour varier la comparaison |

### Résultats

#### Random Forest (`ia/algo_random_forest.py`, figure : `ia/resultats/random_forest.png`)
Réglages : 200 arbres, profondeur max 8, `class_weight="balanced"` (compense les ~15 % de « oui »).
Variables : remplissage J / J-1 / J-2, jours depuis vidage, seuil, jour de la semaine, mois,
type de déchet, quartier. Entraînement 21 345 lignes (2018-2020), test 3 301 lignes (2021).

| Sur 2021 | Précision | Rappel | F1 |
|---|---|---|---|
| Référence sans IA (≥ 60 %) | 0,48 | 0,38 | 0,43 |
| **Random Forest** | 0,36 | **0,65** | **0,46** |
| RF — ordures seules | 0,33 | 0,72 | 0,45 |
| RF — recyclage seul | 0,40 | 0,58 | 0,47 |

Matrice de confusion RF : 305 poubelles pleines bien anticipées, 167 manquées,
546 fausses alertes, 2 283 bien laissées.

**Interprétation :**
- La RF **anticipe 65 % des poubelles qui vont être pleines** contre 38 % pour la règle simple
  → beaucoup moins de débordements, c'est le critère prioritaire du client.
- Contrepartie : plus de fausses alertes (précision 0,36) → quelques passages en trop.
  Choix assumé : un passage inutile coûte un peu de carburant, un débordement est visible des
  citoyens. (Le compromis se règle si besoin avec le seuil de probabilité.)
- Sur les ordures (cas du client), le rappel monte à 0,72.
- Variables les plus utiles : remplissage du jour (47 %) et **jours depuis le dernier vidage**
  (26 %) → la variable qu'on a créée nous-mêmes est la 2e plus importante.
  Le quartier et le seuil comptent peu.

**Limites :** F1 modeste (0,46) : avec une mesure par jour et des paliers de 20 %, prédire
le saut vers 80 % reste difficile (le remplissage dépend de l'affluence, non mesurée).

#### Calcul des tournées + simulation 2021 (`ia/03_simulation_tournees.py`)
Chaque jour de 2021 (122 jours avec données complètes, 33 poubelles, 2 quartiers) :
- **notre solution** visite les poubelles déjà pleines (capteur) + celles que l'IA prédit
  pleines demain ;
- tournée calculée par **plus proche voisin** (depuis le dépôt, toujours aller à la poubelle la
  plus proche, puis retour), 1 camion par quartier ;
- comparaison avec des **tournées fixes** (toutes les poubelles tous les 1, 2 ou 3 jours), car
  la fréquence actuelle du client est inconnue.

| Stratégie | km | Visites | Visites inutiles | Pleines manquées |
|---|---|---|---|---|
| Fixe tous les jours | 199 | 3 992 | 2 829 | 0 |
| Fixe tous les 2 jours | 99 | 1 996 | 1 417 | 584 |
| Fixe tous les 3 jours | 67 | 1 342 | 951 | 772 |
| **Notre solution (capteur + IA)** | 141 | 1 542 | **546** | **167** |

**Interprétation :**
- Par rapport à la tournée quotidienne : **−29 % de km, −81 % de visites inutiles**, au prix de
  167 poubelles pleines non anticipées (qui restent détectées par le capteur le lendemain).
- Par rapport aux tournées fixes moins fréquentes : elles font moins de km mais ratent
  **3,5 à 4,5× plus** de poubelles pleines → débordements. Notre solution est le meilleur
  compromis : on passe **là où il faut**, pas partout ni au hasard.
- Le gain en km est plus faible que celui en visites car les poubelles sont très proches les
  unes des autres (centres-villes, ~1 km) : dès qu'une poubelle est à collecter, le camion
  doit aller dans la zone. Sur une vraie ville avec des centaines de conteneurs éloignés,
  le gain en km serait plus fort.
- Figure `ia/resultats/exemple_tournee.png` : exemple de tournée calculée (utile pour la
  maquette de l'appli chauffeur).

**Hypothèses / limites de la simulation :**
- Dépôt = centre de chaque quartier (position réelle inconnue) ; distances à vol d'oiseau.
- Le plus proche voisin n'est pas optimal (on voit des croisements sur la figure) ; une
  amélioration possible : OR-Tools (solveur de tournées) et prise en compte du trafic /
  zones difficiles d'accès aux heures de pointe (demandé par le client).
- Simulation sur données observées : on ne simule pas l'effet de nos propres vidages.

---

## 4. Fichiers du dépôt
- `ia/01_telecharger.py` — télécharge la base brute (non versionnée)
- `ia/02_preparer.py` — nettoyage → `ia/data/dataset.csv` (entraînement) + `ia/data/journalier.csv` (simulation)
- `ia/commun.py` — code partagé (données, découpage, métriques) : tous les algos sont évalués pareil
- `ia/algo_random_forest.py` — Random Forest ; `ia/algo_A_COPIER.py` — modèle pour ajouter un algo
- `ia/03_simulation_tournees.py` — calcul des tournées et simulation 2021 (tous les modèles)
- Résultats : `ia/resultats/comparaison.csv` et `ia/resultats/simulation_2021.csv`
- `ia/README.md` — description des colonnes
