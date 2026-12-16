# Notes pour l'oral : Smart Waste

> Journal des choix et difficultés, à compléter au fil du projet.
> Rappel des consignes : montrer **la démarche** (choix, difficultés, solutions), pas seulement le résultat.

**Le fil rouge en une phrase :** une première version semblait marcher. En la mesurant honnêtement, on a
découvert qu'elle ne faisait pas mieux qu'une règle simple. On a donc changé de données, de méthode
d'évaluation, de modèle et d'algorithme de tournées, et chaque gain annoncé est maintenant mesuré à
conditions égales.

---

## 0. Notre évolution : comment on en est arrivés là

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

---

## 1. Les bases de données (Partie IoT : « trouver et justifier une base en ligne »)

### Étape 1 : Wyndham, des capteurs (Australie)
**Wyndham Smart Bin Daily Fill level**, Wyndham City Council (banlieue de Melbourne), licence CC BY 2.5 AU
- Lien : https://data.gov.au/data/dataset/660a87c3-480e-498b-bfc3-ec84dc504b1c
- Ce sont des poubelles **Bigbelly** (solaires, à compaction, avec capteur de remplissage) : 33 poubelles,
  **1 mesure par jour**, de juin 2018 à mai 2021, réparties sur 2 quartiers (Werribee, Point Cook).
- Pourquoi on l'a choisie : de vraies poubelles connectées, avec GPS, seuil d'alerte et cycles
  remplissage → alerte → vidage.

### Étape 2 : Cap Atlantique, des collectes (France), devenu le jeu principal
**Tonnages collectés en points d'apport volontaire**, Cap Atlantique (La Baule-Guérande), Licence Ouverte 2.0
- https://www.data.gouv.fr/datasets/tonnages-collectes-en-points-dapport-volontaire-sur-le-territoire-de-cap-atlantique
- Coordonnées GPS des sites : jeux « Points d'apport volontaire » et « … par colonne » de Cap Atlantique.
- **380 633 collectes de 2016 à mars 2026**, sur 15 communes, environ 490 points et 6 flux (verre, ordures
  ménagères, emballages…).
- À chaque collecte, on connaît le **remplissage relevé** (0 vide, 1 ≈ ¼, 2 ≈ ½, 3 ≈ ¾, 4 plein,
  5 débordant) et le **tonnage**.

### Pourquoi on a changé (les limites de Wyndham)
| | Wyndham | Cap Atlantique |
|---|---|---|
| Taille | 33 poubelles | ~490 points, 380 000 collectes |
| Période | 2018-2021 | 2016 → mars 2026 (avant, pendant et après le COVID) |
| Débordements | jamais observés (vidées dès l'alerte) | **observés** (niveau 5 : 0,8 % des collectes) |
| Géographie | 2 zones piétonnes de 200 à 400 m : pas de vrai problème de tournées | 15 communes sur environ 30 km : **vraies tournées** |
| Pays | Australie | **France** (comme notre client) |
| Poids | non | **oui** (tonnage) : rejoint l'idée de départ des balances |

On garde Wyndham pour la **partie capteurs**, car c'est elle qui montre ce qu'apporte une mesure
quotidienne.

### Bases étudiées et écartées
| Base | Pourquoi écartée |
|---|---|
| Mildura (Australie) : ultrasons, mesure horaire, 2021-2023 | Seulement 7 capteurs, valeurs aberrantes (9999) |
| Netvox R718X (Melbourne) | Pilote arrêté en juillet 2024, peu de capteurs |
| Dataset synthétique de Dhaka (Mendeley) | Données **simulées** : peu défendable |
| COMPOSITION (Zenodo, projet UE 2019) | Quelques bacs, sur 1 ou 2 mois seulement |
| Autres jeux data.gouv.fr | Inventaires ou tonnages sans remplissage |

---

## 2. Choix et difficultés (à raconter !)

1. **Pas de vraies données de poids par capteur.** Les bases publiques mesurent le niveau de remplissage
   (ultrasons) ou le relèvent à la collecte. → Notre architecture IoT passe au **capteur ultrasons**
   (moins cher). Le tonnage de Cap Atlantique montre que le poids reste exploitable.
2. **L'IA ne calcule pas le chemin le plus court.** C'est de l'**optimisation** (recherche
   opérationnelle), pas de l'apprentissage. Les rôles sont donc séparés : l'**IA** prédit quels points
   vider, et **OR-Tools** calcule qui les vide et dans quel ordre.
3. **Biais de la politique de collecte de Wyndham.** Wyndham vidait une poubelle dès l'alerte. On
   n'entraîne donc que sur les poubelles pas encore pleines.
4. **Le piège du « un seul point ».** Notre premier Random Forest annonçait 65 % de poubelles pleines
   anticipées, contre 38 % pour la règle « ≥ 60 % ». Mais une règle « ≥ 40 % », sans IA, obtenait le même
   score (précision 0,36, rappel 0,66). Le RF était simplement réglé à un autre endroit de sa courbe.
   → **Leçon : on compare des courbes, ou à risque égal, jamais un point contre un autre.**
5. **Le piège du dépôt.** Le gain de « −29 % de km » venait d'un dépôt placé au milieu des poubelles. Avec
   un dépôt réaliste à 5 km, le gain tombe à **−3 %**. Il manquait aussi la référence « capteur seul ».
6. **COVID.** Contrairement à ce qu'on pensait, Wyndham couvre 2 confinements de Melbourne. Pendant ces
   confinements, la vitesse de remplissage baisse d'environ 28 %. À Cap Atlantique, il y a eu 25 % de
   collectes en moins pendant le confinement de 2020.
7. **Corriger par un « taux de croissance des déchets » ? Non.** Le tonnage de Cap Atlantique ne progresse
   que de +0,7 % par an depuis 2016 (et baisse depuis 2021). Sur Wyndham, multiplier les mesures par 1,10
   ne change aucun palier. Le modèle s'adapte de lui-même grâce aux vitesses récentes.
8. **Distance en « blocs » (Manhattan) ?** On l'a testée face à la vraie route (OSRM). Elle ne donne pas
   de meilleures tournées (+51 % à +164 % par rapport à l'optimum, contre +16 % à +66 % pour le vol
   d'oiseau). Ce qui marche, c'est la
   **vraie distance routière** : tournées 19 à 40 % plus courtes.
9. **Rappel ou précision ?** Les deux comptent. On décide donc par **les coûts** (une visite inutile
   contre un débordement), avec un seuil réglé sur des données de validation.

---

## 3. Partie IA (version finale)

### Le problème posé à l'IA
Avant chaque passage prévu, **prédire le remplissage** du point. On en déduit deux décisions :
- **le sauter**, si le point peut attendre le passage suivant sans déborder ;
- **le rendre obligatoire** dans la tournée, s'il sera plein.

### Protocole (identique pour tous les algos, géré par `ia/commun.py`)
- **Validation walk-forward** : pour chaque année de 2020 à 2023, on entraîne uniquement sur les années
  d'avant et on teste sur l'année.
- Modèle final entraîné sur **2016-2022**. **2023** sert à régler les seuils, et **2024-2026** est le test
  final, regardé une seule fois.
- Toujours au moins **2 références sans IA** : le dernier relevé et la moyenne du point.

### Résultats (test 2024-2026)
| | MAE | Niveau exact | À 1 niveau près | PR-AUC « plein » |
|---|---|---|---|---|
| Sans IA : dernier relevé | 0,786 | 42 % | 82 % | 0,26 |
| Sans IA : moyenne du point | 0,712 | 40 % | 90 % | 0,31 |
| Random Forest | 0,614 | 48 % | 93 % | 0,42 |
| **Gradient Boosting (retenu)** | **0,592** | **49 %** | **94 %** | **0,44** |

→ **17 % d'erreur en moins** que la meilleure méthode sans IA. Les résultats sont stables en
walk-forward (MAE de 0,58 à 0,70 selon l'année).

La variable la plus utile est **le délai depuis le dernier passage**, puis le remplissage moyen du point
et la vitesse récente. L'importance est calculée par permutation.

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

### Économies à risque égal (`ia/03_simulation.py`)
| Passages sautés | Moyenne du point (sans IA) | **Gradient Boosting** | Oracle (limite) |
|---|---|---|---|
| ~7 % | 1,12 % de débordements | **0,92 %** | 0,85 % |
| ~12 % | 1,77 % | **1,28 %** | 0,85 % |
| ~16 % | 3,02 % | **2,24 %** | 0,86 % |

Aujourd'hui, 0,85 % des passages trouvent un conteneur qui déborde.

**Décision retenue :** **8 % de passages en moins** (environ 1 900 par an), pour environ 27 débordements
de plus par an (0,85 % → 0,96 %).

Pour l'accroche : **en 2025, 58 % des passages de Cap Atlantique ont trouvé un conteneur à moitié vide ou
moins.**

### Tournées (`ia/04_tournees.py`) : OR-Tools, un algorithme, pas un modèle entraîné
Test sur le 12/08/2025 (verre, 81 points, vraie route OSRM, journées de 7 h) :

| Méthode | km | Résultat |
|---|---|---|
| 1re version : 1 camion, plus proche voisin | 233 | **15,8 h : impossible** |
| k-means (3 zones) puis itinéraire | 217 | journées déséquilibrées |
| **IA + OR-Tools avec priorités** | **206** | 3 conducteurs, 5,8 h au maximum |

Avec un conducteur absent, OR-Tools sert tous les points obligatoires et ne laisse que 3 points peu
remplis. k-means, lui, dépasse la journée (8 h).

Pourquoi pas KNN ? KNN *classe* un point d'après ses voisins : il ne répartit rien. Pour découper en
zones, on utiliserait k-means, et OR-Tools fait mieux parce qu'il répartit et ordonne en même temps.

### Limites (à dire avant qu'on nous les dise)
- Le remplissage est relevé à la collecte (probablement à l'œil), pas mesuré chaque jour par un capteur.
- La simulation suppose que le remplissage s'additionne d'un passage à l'autre.
- Le dépôt est supposé à Guérande, on compte 6 min par conteneur, et OSRM utilise un profil voiture.
- L'IA capte environ un tiers du potentiel théorique : l'oracle atteint 20 % de passages en moins. Des
  capteurs quotidiens, la météo et le calendrier touristique permettraient d'aller plus loin.

### Stack (100 % gratuite et open source)
- **Prédiction :** scikit-learn (BSD).
- **Tournées :** OR-Tools (Apache 2.0) et OSRM (BSD), hébergé chez nous avec Podman, sur une carte
  OpenStreetMap (ODbL).
- **Données :** licences ouvertes.

---

## 4. Fichiers du dépôt (partie IA)
Voir `ia/README.md`. Dans l'ordre : `01_telecharger.py` → `02_preparer.py` → `algo_*.py` →
`03_simulation.py` → `04_tournees.py`, puis `05_wyndham_capteurs.py` pour la partie capteurs. Les tests
se lancent avec `python -m pytest ia/tests`, et le CI GitHub Actions est dans `.github/workflows/ia.yml`.
