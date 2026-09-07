# 05 · Analyse et prévision des retards de vols aériens

**Où, quand et chez qui les retards se produisent-ils au départ de New York — et peut-on les anticiper ?**

Analyse de 327 346 vols au départ d'EWR, JFK et LGA (2013), depuis l'ingestion des données brutes
jusqu'à un modèle prédictif validé hors échantillon.

**→ [Tableau de bord interactif (Looker Studio)](https://datastudio.google.com/reporting/6b1af328-ecb3-4a83-ac42-0e1895bbdda7)**

`BigQuery` · `dbt Core` · `BigQuery ML` · `Looker Studio` · `Python`

![Vue d'ensemble](docs/images/01-vue-ensemble.png)

---

## Le problème

**Persona :** une compagnie aérienne opérant depuis New York, qui doit décider où affecter
ses moyens de renfort et comment construire son programme de vol.

La question n'est pas « combien de retards ? » mais **« sur quoi agir en premier ? »**.
Un classement ne répond pas à ça : il faut distinguer ce qui est fréquent de ce qui est grave,
et ce qui relève de la compagnie de ce qui relève des conditions d'exploitation.

**Quatre questions de cadrage :**

1. Quels aéroports et quelles compagnies accumulent le plus de retard, **en taux** ?
2. Quelle est l'incidence de la **saison** et de l'**heure** ?
3. Quelle est l'incidence de la **météo** ?
4. Peut-on **prévoir** le risque de retard d'un vol ?

**Convention de mesure :** un vol est en retard au-delà de **15 minutes** (norme DOT,
*on-time performance*). Toutes les amplitudes comparées dans ce README sont mesurées sur le
**retard au départ** — celui que la compagnie contrôle.

## Les données

Jeu de données **nycflights13** : l'intégralité des vols commerciaux au départ des trois aéroports
new-yorkais en 2013, avec les dimensions compagnies, aéroports, appareils et météo horaire.

| Table | Contenu |
|---|---|
| `flights` | 336 776 vols |
| `airlines` | 16 compagnies |
| `airports` | 1 458 aéroports |
| `planes` | 3 322 appareils |
| `weather` | Relevés horaires par aéroport |

Le jeu est régénéré par [`export.py`](export.py) depuis le paquet Python `nycflights13`,
puis chargé dans BigQuery. **Les CSV ne sont pas versionnés** (33 Mo pour le seul `flights.csv`) :
le dépôt contient le moyen de les produire, pas leur contenu.

**Périmètre retenu :** 327 346 vols après exclusion des vols annulés (`arr_delay IS NULL`).

## L'architecture

```
CSV (export.py)
   ↓
BigQuery — 5 tables brutes
   ↓
dbt · staging (4 vues)     stg_flights · stg_airlines · stg_airports · stg_weather
   ↓                        nettoyage, renommage en français, exclusion des annulations
dbt · marts (4 tables)     fait_vols                    schéma en étoile
   ↓                        fait_vols_enrichi            dimensions dérivées + indicatrices
   ↓                        mart_performance_compagnies  standardisation indirecte
   ↓                        mart_risque_vols             scoring du 4e trimestre
   ↓
BigQuery ML                modele_planification · modele_exploitation
   ↓
Looker Studio              4 pages
```

**8 modèles dbt, 19 tests** — dont un test singulier qui vérifie qu'aucune jointure ne duplique
de vol : `fait_vols_enrichi` doit contenir exactement autant de lignes que `fait_vols`.

**Deux choix de conception structurants :**

- **Les règles métier sont figées le plus en amont possible.** Conversion de fuseau horaire,
  seuil de retard, libellés, segmentations : tout est calculé une fois dans `fait_vols_enrichi`.
  Looker Studio se contente d'agréger.
- **Les indicateurs de retard sont des variables indicatrices 0/1.** Leur somme donne un nombre
  de vols, leur moyenne donne un taux — sans champ calculé côté BI, et le taux reste juste
  quel que soit le filtre appliqué par l'utilisateur.

---

## Résultats

### 1. Le retard naît au sol, à New York — pas en route

| Scénario | Vols | Part |
|---|---|---|
| Parti à l'heure → arrivé à l'heure | 235 822 | 72,0 % |
| Parti à l'heure → arrivé en retard | 21 236 | 6,5 % |
| Parti en retard → **rattrapé** | 13 894 | 4,2 % |
| Parti en retard → arrivé en retard | 56 394 | 17,2 % |

**73 % des retards à l'arrivée étaient déjà des retards au départ**, et **seuls 20 % des départs
en retard sont rattrapés en vol**. Quatre vols en retard sur cinq le restent.

La conséquence opérationnelle est directe : la stratégie « on rattrapera en l'air » ne fonctionne pas.
Le levier est la prévention au sol, et il appartient entièrement à la compagnie.

### 2. L'heure de départ est de loin le premier facteur

![Quand agir](docs/images/03-quand-agir.png)

| Variable | Amplitude (taux de retard au départ) |
|---|---|
| **Heure de départ** | 6,0 % → 37,1 % — **31,1 pts** |
| Compagnie | 12,2 % → 30,4 % — 18,2 pts |
| Saison | 13,8 % → 29,5 % — 15,7 pts |
| Météo (visibilité) | 20,0 % → 35,4 % — 15,4 pts |
| Aéroport de départ | 18,8 % → 24,5 % — 5,7 pts |
| Distance | 19,7 % → 22,9 % — 3,2 pts |

Un vol programmé à 5 h part à l'heure **9 fois sur 10**. Le même vol à 21 h, **6 fois sur 10**.
La courbe est monotone croissante de 5 h à 21 h, sans accident : ce n'est pas du bruit,
c'est un mécanisme de propagation — chaque avion en retard contamine ses rotations suivantes.

**Double peine :** le taux de rattrapage s'effondre en parallèle, de **29 % à 5 h** à **14 % à 21 h**
et **9 % à 22 h**. Le retard du soir est à la fois plus fréquent et moins réparable.

### 3. La météo n'est pas le coupable qu'on croit

Une visibilité inférieure à 2 milles fait passer le taux de retard de **20 % à 35 %** — le risque
est presque doublé. Mais ces conditions ne concernent que **5,3 % des vols**, et 83 % des vols
partent par temps parfaitement dégagé.

Résultat : **la météo n'explique qu'environ 7 % des retards** à l'échelle du programme.

C'est la distinction entre **risque relatif** (l'intensité) et **fraction attribuable** (le poids réel).
Un facteur peut tripler le risque d'un vol donné et ne rien peser sur le système s'il est rare.
Attribuer les retards à la météo est vrai au niveau du vol et faux au niveau de l'exploitation.

### 4. Une compagnie sur seize porte 75 % des retards inexpliqués

![Où agir](docs/images/02-ou-agir.png)

Le classement brut est trompeur : les compagnies ne volent pas aux mêmes heures, ni aux mêmes
saisons, ni par la même météo. Comparer leurs taux bruts revient à comparer un boulanger de nuit
à un boulanger de jour sur leur consommation de café.

**Méthode : standardisation indirecte.** Pour chaque cellule (heure × saison × visibilité), on
calcule le taux de retard moyen toutes compagnies confondues. Pour chaque compagnie, on somme
ces taux vol par vol — on obtient le **nombre de retards attendus** si elle était parfaitement
dans la moyenne à conditions identiques. Le ratio observé / attendu isole sa responsabilité propre.

| Compagnie | Observé | Attendu | Ratio |
|---|---|---|---|
| ExpressJet | 30,4 % | 21,2 % | **1,43** |
| Southwest | 26,9 % | 19,6 % | **1,37** |
| JetBlue | 22,7 % | 22,2 % | 1,02 |
| Envoy Air | 21,0 % | 22,0 % | 0,95 |
| US Airways | 12,2 % | 19,5 % | **0,62** |

**Ce que la méthode change concrètement :**

- **ExpressJet est confirmée** — 43 % de retards de plus que son programme de vol ne l'explique.
  Elle concentre à elle seule **75 % de tous les retards inexpliqués** (4 653 vols excédentaires).
- **JetBlue et Envoy sont innocentées.** Leur mauvais score brut venait entièrement de leurs
  horaires. Sans ce contrôle, un plan d'action aurait été lancé sur un problème inexistant.
- **Southwest est révélée.** Sixième en taux brut, deuxième en ratio : elle vole à des heures
  favorables et gâche cet avantage.

L'effet compagnie **résiste à l'ajout de la saison et de la météo** : les ratios ne bougent pas de
plus de 0,03. Il est donc orthogonal aux conditions d'exploitation.

### 5. Une hypothèse séduisante, testée et rejetée

Trois classements convergents — compagnies régionales, petites destinations, court-courrier —
suggéraient une cause unique : le **type de route**. L'hypothèse était plausible et vérifiable.

**Elle est fausse.** La distance ne pèse que 3,2 points d'amplitude, dix fois moins que l'heure,
et son effet n'est même pas monotone (le moyen-courrier est plus dégradé que le court-courrier).
Trois compagnies régionales affichent par ailleurs trois verdicts opposés (0,95 · 1,06 · 1,43) :
ce n'est pas le modèle d'exploitation qui est en cause, c'est ExpressJet spécifiquement.

---

## La prévision

![Anticiper](docs/images/04-anticiper.png)

**Deux modèles de régression logistique** entraînés dans BigQuery ML, en SQL.

La distinction entre les deux n'est pas technique mais opérationnelle : **la météo n'est pas connue
au moment où l'on construit un programme de vol.** Un modèle de planification qui s'en servirait
prédirait avec une information qu'il n'aurait pas eue — une fuite de données.

| Modèle | Horizon | Variables | AUC | Log loss |
|---|---|---|---|---|
| Planification | semaines / mois | heure, jour, saison, compagnie, aéroport, distance | 0,691 | 0,460 |
| Exploitation | quelques heures | + visibilité, vent, précipitations | **0,709** | **0,448** |

*Repères : AUC 0,5 et log loss 0,485 pour un modèle qui prédirait le taux moyen du trimestre.*

**Validation temporelle :** apprentissage sur janvier-septembre, test sur octobre-décembre.
Un découpage aléatoire aurait laissé le modèle apprendre sur des vols du 15 juillet pour prédire
des vols du 15 juillet. En production, on prédit l'avenir à partir du passé.

Ce protocole impose une contrainte de modélisation : le mois est remplacé par la **saison**, sinon
octobre, novembre et décembre seraient trois valeurs jamais vues à l'apprentissage.

### Ce que le modèle sait faire

Scoring des **81 437 vols du 4e trimestre**, que le modèle n'a jamais vus :

| Niveau de risque | Vols | Risque prédit | **Retard réel** |
|---|---|---|---|
| Faible | 42 393 | 9,3 % | **10,1 %** |
| Modéré | 27 481 | 19,5 % | **23,1 %** |
| Élevé | 10 760 | 29,8 % | **40,4 %** |
| Très élevé | 803 | 47,0 % | **56,3 %** |

**Un rapport de 1 à 5,6** entre le groupe le plus sûr et le plus risqué.

> Les niveaux Élevé et Très élevé regroupent **11 563 vols, soit 14 % du programme**, avec un taux
> de retard réel de **41,5 %** — plus du double de la moyenne du trimestre (18,9 %).

Concentrer les moyens de renfort sur ces 14 % couvre 30 % des retards du trimestre.

### Ce que le modèle ne sait pas faire

**Il sous-estime systématiquement.** Chaque niveau prédit moins de retards qu'il n'en survient.
Le classement est juste, le niveau ne l'est pas — ce sont deux qualités distinctes, et elles ne
progressent pas ensemble.

Un biais régulier se corrige par recalibration ; c'est la première piste d'amélioration identifiée.

**Un résultat qui valide l'ensemble :** les sept vols les plus risqués du trimestre sont tous des
vols **ExpressJet du 29 décembre à 20 h**. La pire compagnie × l'heure la plus dégradée × le mois le
plus difficile. Le modèle, entraîné sans jamais voir décembre, retrouve seul la combinaison que
l'analyse descriptive avait identifiée. Deux méthodes indépendantes, une même conclusion.

---

## Limites

- **Une seule année (2013).** Aucune tendance pluriannuelle n'est mesurable, et la validation
  temporelle repose sur un unique trimestre de test.
- **Trois aéroports de départ.** Les conclusions valent pour New York, pas pour le trafic américain.
- **La météo est mesurée à l'aéroport de départ**, pas sur la route. Les orages d'été saturent
  l'espace aérien sans dégrader la visibilité au sol : c'est probablement pourquoi la saisonnalité
  pèse davantage que la variable météo elle-même.
- **Les causes non observables dominent.** Panne, équipage indisponible, avion arrivé en retard de
  sa rotation précédente, régulation du contrôle aérien : rien de tout cela n'est dans les données.
  Un AUC de 0,71 est cohérent avec cette limite, et il faut la dire plutôt que de la masquer.
- **Le modèle sous-estime le risque** (voir ci-dessus).

**[→ Journal technique](docs/journal-technique.md)** — les treize pièges rencontrés
pendant ce projet et leur méthode de diagnostic : fuseaux horaires, paradoxe de
l'exactitude, moyenne de ratios, hypothèse invalidée, fuite de données.

## Reproduire le projet

**Prérequis :** un projet Google Cloud avec BigQuery (le mode Sandbox suffit — gratuit, sans
facturation), Python 3, `dbt-core` et `dbt-bigquery`, et `gcloud` authentifié.

```bash
# 1. Générer les CSV depuis le paquet nycflights13
python export.py

# 2. Charger les 5 CSV dans un dataset BigQuery nomme "aviation" (emplacement US)

# 3. Construire le pipeline
cd aviation_dbt
dbt build          # 8 modèles + 19 tests

# 4. Entraîner les modèles BigQuery ML
#    Exécuter dans la console BigQuery, dans cet ordre :
#      analyses/ml_01_modele_planification.sql
#      analyses/ml_02_modele_exploitation.sql

# 5. Construire le mart de scoring (dépend des modèles ML ci-dessus)
dbt run --select mart_risque_vols
```

**Dépendance non gérée par dbt :** `mart_risque_vols` appelle `ML.PREDICT` sur un modèle BigQuery ML
référencé par son nom complet. dbt ignore cette dépendance et ne saura pas l'ordonner — d'où
l'ordre explicite ci-dessus.

## Structure du dépôt

```
05-prevision-retards-vols/
├── README.md
├── export.py                       génération des CSV depuis nycflights13
├── docs/
│   ├── journal-technique.md        pièges rencontrés et diagnostic
│   └── images/                     captures du tableau de bord
└── aviation_dbt/
    ├── dbt_project.yml
    ├── models/
    │   ├── staging/                4 vues + tests d'intégrité référentielle
    │   └── marts/                  4 tables + tests
    ├── analyses/                   SQL des modèles BigQuery ML (non matérialisé par dbt)
    └── tests/                      test singulier anti-duplication
```

---

*Projet 05 du portfolio [data-analytics-portfolio](https://github.com/jovick-fotsing/data-analytics-portfolio) · Jovick Fotsing*
