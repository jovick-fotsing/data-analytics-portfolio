# ⚡ NeoBorne — Plateforme de données d'un réseau de recharge électrique

> **Chaîne de données complète sur Microsoft Fabric** : 9 formats de fichiers sources,
> une architecture médaillon bronze → silver → gold, et un rapport de pilotage en Direct Lake.
>
> **258 130 € de chiffre d'affaires fantôme identifiés et retirés** avant qu'ils n'arrivent
> dans un tableau de bord de direction.

![Rapport de pilotage — page Ventes](docs/images/34_rpt_pilotage_ventes.png)

---

## Le contexte

NeoBorne exploite un réseau de recharge pour véhicules électriques en France :
**180 stations, 1 045 points de charge, 390 000 sessions** sur deux ans. La direction veut
savoir combien le réseau rapporte, où il tombe en panne, et quelle offre commerciale
dégage le plus de marge.

Les données arrivent de partout : un CSV d'export, un XML de prestataire, un classeur Excel
rempli à la main, une API REST paginée, un GeoJSON, du JSONL, du Parquet, et un flux temps
réel. Chaque source ment à sa manière.

> *Projet personnel. NeoBorne est une entreprise fictive et le jeu de données a été
> généré pour ce projet : volumes, formats de fichiers et anomalies reproduisent ceux
> d'un réseau de recharge réel, mais aucun chiffre ne correspond à une entreprise existante.*

---

## Les chiffres qui comptent

| | |
|---|---|
| **258 130 €** | de chiffre d'affaires qui n'existaient pas, retirés de la couche silver |
| **3 205 sessions** | mises en quarantaine, chacune avec son motif — **aucune supprimée** |
| **12 085 comptes → 12 000 clients** | dédoublonnés sans perdre une seule session |
| **4,9×** | les bornes d'un constructeur tombent en panne cinq fois plus que les autres, **à usage équivalent** |
| **4 270 899 €** | de marge sur l'énergie, calculée au prix spot horaire du marché |
| **36 610 €** | reçus pour acheter de l'électricité, sur 37 063 sessions à prix spot négatif |

---

## L'architecture

```mermaid
flowchart LR
    subgraph SOURCES[" 9 formats sources "]
        direction TB
        S1["CSV · XML · XLSX"]
        S2["API REST · GeoJSON"]
        S3["JSONL · Parquet"]
        S4["Flux temps réel"]
    end

    subgraph BRONZE["🥉 LH_Bronze — la preuve"]
        direction TB
        B1["11 tables, tout en texte<br/>Archive binaire horodatée"]
    end

    subgraph SILVER["🥈 LH_Silver — la vérité"]
        direction TB
        V1["8 tables typées et nettoyées<br/>Quarantaine + rapport qualité<br/>SCD type 2"]
    end

    subgraph GOLD["🥇 WH_Gold — la réponse"]
        direction TB
        G1["Modèle en étoile T-SQL<br/>2 faits · 5 dimensions<br/>Marge calculée au prix spot"]
    end

    subgraph RESTIT[" Restitution "]
        direction TB
        R1["SM_NeoBorne<br/>Direct Lake"]
        R2["RPT_Pilotage<br/>3 pages"]
    end

    SOURCES --> BRONZE --> SILVER --> GOLD --> RESTIT
```

**bronze = la preuve · silver = la vérité · gold = la réponse.**

Quatre méthodes d'ingestion, choisies selon la source : chargement par l'interface,
**pipeline Data Factory**, **Dataflow Gen2**, et **notebooks PySpark** pour les formats
que les outils visuels ne savent pas lire.

### Le modèle dimensionnel

![Schéma gold](docs/images/22_schema_gold_constellation.png)

Une **constellation** : deux tables de faits qui partagent deux dimensions. C'est elle qui
permet de croiser les recharges et les pannes d'une même station **sans aucune relation
entre les deux faits**.

---

## Stack technique

| Couche | Outils |
|---|---|
| **Ingestion** | Data Factory · Dataflow Gen2 (M) · Notebooks PySpark · API REST · Eventstream |
| **Stockage** | OneLake · Delta Lake · Lakehouse · Warehouse |
| **Transformation** | PySpark · Spark SQL · T-SQL (procédures stockées, transactions) · Power Query M |
| **Temps réel** | Eventstream · Eventhouse · KQL · Real-Time Dashboard |
| **Restitution** | Modèle sémantique Direct Lake · DAX · Power BI |
| **Qualité** | Quarantaine motivée · rapport qualité historisé · contrôles de grain |

---

## Ce que j'ai construit

Le cœur du projet, et ce sur quoi je peux répondre en détail :

### Le pipeline d'ingestion — deux étages, deux formats

`Archiver` en **Binary**, `Charger` en **DelimitedText**. Une copie binaire ne parse rien :
elle ne peut ni perdre une ligne, ni mal lire un séparateur. L'archive est **la preuve** de
ce qui a été livré ; si le parsing se trompe ensuite, l'original est intact et on rejoue.

Partition `date_chargement=` au format Hive, reconnue automatiquement par Spark — c'est
elle qui permet de dédoublonner en gardant le chargement le plus récent.

→ [`src/pipeline/PL_Ingestion.md`](src/pipeline/PL_Ingestion.md)

### Les garde-fous — conçus après un incident réel

Une activité de copie a été **verte pendant plusieurs exécutions sans rien copier** : son
filtre cherchait `*.csv`, le fichier était un `.parquet`. Une copie binaire n'a pas de
compteur `rowsCopied` : rien ne la trahissait.

Le correctif : une activité **Échec** derrière chaque copie, déclenchée par un compteur à
zéro — `filesWritten` pour le binaire, `rowsCopied` pour le texte.

> **« Réussi » ne veut pas dire « a fait quelque chose ».** C'est devenu le fil rouge du projet.

### Une fonction de reprise sur incident réseau

L'API météo a coupé au milieu d'une boucle de 30 villes, perdant les 22 déjà récupérées.
`appel_meteo()` retente 4 fois avec un délai qui double — et **ne retente que les erreurs
passagères** (timeout, 429, 5xx). Une 4xx vient de la requête : la retenter donnerait le
même résultat.

Doublée d'une reprise sur archive : une ville déjà récupérée n'est pas redemandée.

→ [`src/notebooks/NB_API_Meteo.ipynb`](src/notebooks/NB_API_Meteo.ipynb)

### La fonction `installer()`

L'interface de dépôt de Fabric refuse le caractère `=` dans un chemin, alors que Spark
l'attend pour reconnaître une partition. Principe retenu : **déposer où l'interface accepte,
ranger en Python où Spark attend.**

### Le Dataflow Gen2 et sa lecture critique

→ [`src/dataflow/DF_Tarifs.md`](src/dataflow/DF_Tarifs.md) — les 5 scripts M, et trois
observations tirées du code : la technique du `Table.Skip` conditionnel (robuste à l'ajout
d'une ligne d'en-tête), la traçabilité posée sur une seule requête sur quatre, et un chemin
de traçabilité écrit en dur qui pointe vers un fichier inexistant.

### Le rapport de pilotage et son thème

Trois pages, trois questions. Thème Power BI personnalisé, dont la palette est **validée**
sur les critères d'accessibilité : séparation pour les daltoniens (ΔE 11,8 pour un seuil de 8)
et lisibilité en vision normale (20,5 pour un seuil de 15).

→ [`powerbi/`](powerbi/)

---

## Les 10 anomalies trouvées, et ce que j'en ai fait

C'est la partie du projet dont je suis le plus satisfait. Chaque anomalie a été **mesurée**,
puis traitée par une règle **justifiée**, puis **prouvée** par un chiffre.

| # | Anomalie | Règle appliquée | Preuve |
|---|---|---|---|
| **A1** | 8 valeurs de `constructeur` pour 4 constructeurs réels (casse incohérente) | Table de correspondance, **pas** `initcap()` qui casserait `EkoCharge` | 4 constructeurs, 1 045 lignes conservées |
| **A2** | Toutes les colonnes en texte, virgule décimale | Fonction de conversion dédiée | — |
| **A3** | 3 formats de date mélangés… puis un 4ᵉ non documenté | Parseur regex sur les 10 premiers caractères | **103 dates perdues → 0** |
| **A4** | 3 083 lignes en double sur `session_id` | `row_number()` sur fenêtre, garde le chargement le plus récent | 388 600 → 385 517 |
| **A5** | 70 heures manquantes dans la série des prix spot | **Marge vide, jamais à zéro** | 1 541 sessions sans marge, comptées |
| **A6** | 3 écritures différentes du même montant, dont un **espace insécable** | Nettoyage par liste blanche de caractères | — |
| **A7** | 182 stations chargées pour 180 annoncées | Cause trouvée : 2 stations livrées **en double** avec le suffixe `(renommée)` | `ROW_NUMBER` sur `station_id` |
| **A8** | 103 dates d'installation perdues **silencieusement** | 4ᵉ format de date non couvert par le parseur | 103 → 0 |
| **A9** | 2 stations avec **latitude et longitude inversées** (en plein golfe de Guinée) | `CASE WHEN latitude < 30` — la France est entre 41° et 51° | 2 corrigées |
| **D-bis** | 3 incidents de **nommage** d'objets produits par des outils visuels | Vérifier le nom réellement produit avant d'écrire le code en aval | 1 sur 3 cassait du code |

**Détail complet, avec le code de chaque règle :** [`docs/anomalies.md`](docs/anomalies.md)

### Le contrôle qui ment

![Code généré par IA — les dégâts](docs/images/17_ia_prompt_paresseux_degats.png)

Un code généré par IA pour nettoyer une table de maintenance : propre, commenté, **sans
aucune erreur à l'exécution**. Il avait perdu **1 243 interventions et 18,6 % du budget**.

Et son contrôle « 0 date vide » affichait **vert** — parce que les lignes qui auraient montré
le problème avaient déjà été supprimées deux instructions plus haut.

> **Un contrôle de qualité n'a de sens que lu à côté du comptage des lignes.**
> Vert sur une table amputée ne veut rien dire.

---

## La quarantaine : on ne supprime jamais

![Rapport qualité](docs/images/06_rapport_qualite_7_regles.png)

Sept règles, deux niveaux de gravité :

- **Bloquant** — la ligne fausserait les chiffres : elle part en quarantaine, avec son motif
- **Avertissement** — la ligne est utilisable mais incomplète : elle reste, signalée

Un montant vide est un **avertissement** (la session a eu lieu, son énergie compte).
Un montant multiplié par 10 est **bloquant**.

```
3 205 en quarantaine + 382 312 valides = 385 517   ← aucune ligne perdue
```

Supprimer, c'est perdre la preuve. Le jour où la direction demande pourquoi le chiffre
d'affaires a baissé de 258 130 € entre deux versions du rapport, il faut pouvoir montrer les
lignes écartées **une par une, avec leur motif**.

Et le rapport qualité est **historisé** : si le nombre de bornes inconnues passe de 963 à
5 000 au prochain chargement, quelqu'un a changé quelque chose à la source — et on le sait
avant la direction.

---

## Les résultats métier

### Les bornes d'un constructeur tombent 4,9 fois plus en panne

![Disponibilité par constructeur](docs/images/35_rpt_pilotage_fiabilite.png)

| Constructeur | Points | Disponibilité | Pannes par borne | Taux d'utilisation |
|---|---|---|---|---|
| EkoCharge | 242 | 99,33 % | 2,10 | 2,93 % |
| Voltaris | 364 | 99,29 % | 2,28 | 2,96 % |
| Nordwatt | 245 | 99,29 % | 2,24 | 3,11 % |
| **Amperio** | **194** | **96,58 %** | **5,91** | **3,03 %** |

**Et ce n'est pas un effet de l'usage.** Le taux d'utilisation d'Amperio est exactement la
moyenne des trois autres. Ces bornes ne sont ni plus ni moins sollicitées : elles tombent
simplement plus souvent en panne.

Sans la colonne « taux d'utilisation », un responsable achats pouvait répondre « normal,
elles tournent plus ». Avec, il ne peut plus.

### La marge dépend de l'offre, et c'est contre-intuitif

![Marge par offre](docs/images/36_rpt_pilotage_marge.png)

| Offre | Marge par kWh |
|---|---|
| Paiement carte bancaire | **0,496 €** |
| Essentiel | 0,435 € |
| Plus | 0,348 € |
| Pro Flotte | **0,301 €** |

Les clients de passage font **15 % des sessions et 20 % de la marge**. Les flottes font
**40 % des sessions et 32 % de la marge**.

La bonne formulation n'est pas « les flottes rapportent moins ». C'est : **à volume égal
d'énergie, une flotte rapporte 39 % de moins qu'un passant — l'abonnement mensuel et la
régularité compensent-ils l'écart ?** C'est une question pour la direction commerciale, pas
une conclusion d'analyste.

### La concentration du réseau

**10 stations — 5,6 % du réseau — font 27,4 % du chiffre d'affaires.** Huit sur dix sont des
aires d'autoroute, qui représentent à elles seules **73,6 % du CA**.

---

## Les limites, assumées

Un projet honnête dit ce qu'il ne fait pas.

| Limite | Pourquoi c'est important de le dire |
|---|---|
| **La « marge » n'est pas la marge de l'entreprise** | C'est la marge sur l'achat d'énergie. Réseau, taxes, maintenance (2,2 M€) et amortissement du parc (29 M€) ne sont pas déduits. **La maintenance seule absorbe plus de la moitié de cette marge.** La colonne s'appelle `marge_energie_ht_eur`, pas `marge` — un nom trop court finit par être lu comme une promesse. |
| **Une session de 3 h est valorisée au prix de sa 1ʳᵉ heure** | Approximation raisonnable pour un premier modèle, mais elle doit être dite |
| **La mesure de disponibilité mélange deux fenêtres temporelles** | Le dénominateur s'arrête à la dernière session, le numérateur inclut un mois de maintenance de plus. L'indisponibilité est surestimée de ~4,5 %, **de façon identique sur les quatre constructeurs** : le classement n'est pas affecté, le niveau absolu est pessimiste |
| **Les garde-fous du pipeline sont conçus mais non posés** | Faute de temps avant la fin de l'accès à l'environnement. C'est la première chose à refaire |
| **Les tests Copilot n'ont pas été faits** | Copilot exige une capacité Fabric payante. Le travail de nommage et de description, lui, est fait — et sert autant aux collègues qu'à une IA |

---

## Structure du dépôt

```
04-neoborne-fabric/
├── src/
│   ├── notebooks/     13 notebooks PySpark, résultats inclus
│   ├── sql/           création des tables, procédure de chargement, vue, contrôles
│   ├── pipeline/      PL_Ingestion — configuration complète
│   ├── dataflow/      DF_Tarifs — les 5 scripts M
│   ├── eventstream/   ES_Telemetrie — flux temps réel
│   └── kql/           requêtes de supervision
├── powerbi/           rapport (.pbix, .pdf, .pptx) · thème · dashboard temps réel
└── docs/
    ├── journal-technique.md   le récit complet, module par module
    ├── anomalies.md           le registre des 10 anomalies, avec le code
    ├── architecture.md        les choix techniques et leurs justifications
    ├── modele-gold.md         les 7 fiches du modèle dimensionnel
    ├── SM_NeoBorne.md         les 12 mesures DAX
    └── images/                46 captures
```

---

## Me contacter

- **LinkedIn** : [linkedin.com/in/jovick-fotsing](https://linkedin.com/in/jovick-fotsing)
- **Portfolio** : [les autres projets](../)
