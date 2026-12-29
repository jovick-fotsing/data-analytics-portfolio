# Architecture technique

> Version 1.0 — validée le 29/12/2026. Références : `docs/fonctionnel/03-dictionnaire-kpi.md` (indicateurs K1 à K15), `docs/fonctionnel/06-plan-de-recette.md` (tests R01 à R20).

**En une phrase :** Python télécharge et prépare les données en local, BigQuery stocke le modèle en étoile final et sert au contrôle en SQL, Power BI restitue.

---

## 1. Vue d'ensemble

```mermaid
flowchart LR
    A["data.gouv.fr<br/>contrôle sanitaire<br/>(ZIP par année)"] --> B
    I["INSEE<br/>populations 2023"] --> B
    subgraph LOCAL["Poste local (Python)"]
        B["1. Ingestion<br/>téléchargement + décompression"] --> C[("2. raw<br/>CSV d'origine, intacts")]
        C --> D["3. Transformation<br/>pandas : types, doublons,<br/>codes communes"]
        D --> E[("staging<br/>Parquet")]
        E --> F["4. Modélisation<br/>étoile : faits + dimensions"]
        F --> G[("marts<br/>Parquet")]
    end
    subgraph CLOUD["BigQuery Sandbox"]
        H[("dataset eau_marts<br/>tables de l'étoile")]
        K["vues SQL<br/>KPI + contrôles"]
        H --> K
    end
    G -->|chargement| H
    K --> P["5. Restitution<br/>Power BI (5 pages)"]
    H --> P
```

| Couche | Contenu | Emplacement | Outil | Versionné dans Git ? |
|---|---|---|---|---|
| raw | Fichiers d'origine, jamais modifiés | `C:\Users\fotsi\Dev\data-eau\raw\` | Python (téléchargement) | Non (taille, reproductible) |
| staging | Une table propre par fichier source, bons types, sans doublon | `data-eau\staging\*.parquet` | Python / pandas | Non |
| marts | Tables de l'étoile, prêtes à analyser | `data-eau\marts\*.parquet` puis BigQuery | Python, puis chargement BigQuery | Non (données) ; oui pour le code |
| vues | Calcul des KPI, requêtes de contrôle | BigQuery, dataset `eau_marts` | SQL | Oui (`src/sql/`) |
| restitution | Tableau de bord | `dashboard/` (fichier .pbix + captures) | Power BI Desktop | Oui (captures) |

**Pourquoi trois couches de données ?** Si une règle de nettoyage est fausse, on la corrige et on relance à partir de `raw`, sans retélécharger. Si l'étoile change, on la reconstruit depuis `staging`, sans refaire le nettoyage.

## 2. Choix des outils

| Outil | Rôle | Pourquoi lui (lien avec la matrice d'écart de la phase 0) |
|---|---|---|
| Python (pandas) | Ingestion, nettoyage, construction de l'étoile | Compétence demandée dans 40 % des offres DA (56 % chez les clients finaux) ; gratuit, sans limite de volume en local |
| Parquet | Format des couches staging et marts | Compact, rapide, garde les types (texte, date, nombre) ; évite de relire 2 Go de CSV à chaque fois |
| BigQuery Sandbox | Stockage de l'étoile, vues SQL | GCP / BigQuery cité dans 24 % des offres DA ; gratuit ; SQL avancé |
| SQL | Indicateurs et vérification « par deux chemins » | Cité dans 79 % des offres DA |
| Power BI Desktop | Tableau de bord | Cité dans 60 % des offres DA ; point fort existant (PL-300) |
| Git / GitHub | Versionnement du code et de la documentation | Cité dans 22 % des offres DA |

**Contraintes BigQuery Sandbox** (documentation officielle, vérifiée en phase 1) : 10 GiB de stockage cumulés sur la vie du compte, non rendus après suppression ; 1 TiB de requêtes par mois ; tables supprimées automatiquement après 60 jours ; pas d'instructions de modification (DML). Conséquences :

- seules les tables finales de l'étoile sont chargées, jamais les CSV bruts ;
- chaque chargement est noté avec son volume dans `docs/journal-technique.md` ;
- un projet GCP dédié au projet 07 est créé (`p07-qualite-eau`), séparé du projet 05 ;
- les tables sont rechargées depuis les Parquet si elles expirent ; les vues expirent aussi après 60 jours, d'où leur code gardé dans `src/sql/` pour les recréer.

## 3. Modèle de données : une constellation de deux étoiles

Deux tables de faits partagent les mêmes dimensions.

| Table de faits | Grain (une ligne =) | Sert à | Volume estimé, 3 ans |
|---|---|---|---|
| `fait_prelevement` | un prélèvement | K1 à K9, K11 à K13 ; hypothèses H1, H3, H4, H5 | ~500 000 lignes |
| `fait_analyse_limite` | une analyse d'un paramètre soumis à une **limite de qualité** | K10, K14, K15 ; hypothèse H2 | quelques millions de lignes (environ 42 % des analyses en Haute-Garonne 2025 ont une limite) |

Les volumes sont des ordres de grandeur, extrapolés depuis la Haute-Garonne ; ils seront mesurés en phase 4 (test R01).

**Pourquoi pas une seule table au grain « analyse » ?**

1. Presque tous les KPI se calculent par prélèvement. Au grain analyse, chaque taux demanderait de compter les prélèvements distincts, plus lent et source de double comptage dans Power BI.
2. Les analyses sans limite de qualité ne servent à aucun indicateur sanitaire : les charger coûterait du quota BigQuery pour rien.

```mermaid
erDiagram
    dim_date ||--o{ fait_prelevement : "date_key"
    dim_reseau ||--o{ fait_prelevement : "cd_reseau"
    dim_date ||--o{ fait_analyse_limite : "date_key"
    dim_reseau ||--o{ fait_analyse_limite : "cd_reseau"
    dim_parametre ||--o{ fait_analyse_limite : "cd_parametre"
    fait_prelevement ||--o{ fait_analyse_limite : "reference_prel"
    dim_reseau ||--o{ pont_reseau_commune : "cd_reseau"
    dim_commune ||--o{ pont_reseau_commune : "code_insee"

    fait_prelevement {
        string reference_prel PK
        int date_key FK
        string cd_reseau FK
        bool nc_bacterio_limite
        bool nc_chimique_limite
        bool nc_bacterio_reference
        bool nc_chimique_reference
        bool nc_sanitaire
        bool nc_fonctionnement
        bool conclusion_s
    }
    fait_analyse_limite {
        string reference_prel FK
        int date_key FK
        string cd_reseau FK
        string cd_parametre FK
        float valeur
        string unite
        float limite_qualite
        bool depassement
    }
    dim_date {
        int date_key PK
        date date
        int annee
        int mois
        string saison
    }
    dim_reseau {
        string cd_reseau PK
        string nom_reseau
        int nb_communes
        float population_desservie
        bool dans_portefeuille
        string region_principale
        int nb_prelevements
    }
    dim_commune {
        string code_insee PK
        string nom_commune
        string departement
        string region
        int population
    }
    dim_parametre {
        string cd_parametre PK
        string libelle
        string famille
    }
    pont_reseau_commune {
        string cd_reseau FK
        string code_insee FK
        float poids_population
    }
```

### Rôle de chaque table

| Table | Une ligne = | Colonnes source (fichiers SISE-Eaux / INSEE) | Règles de gestion |
|---|---|---|---|
| `fait_prelevement` | un prélèvement distinct | PLV : `referenceprel`, `cdreseau`, `dateprel`, colonnes `plvconformite*` | Une seule ligne par `referenceprel` (PLV répète le prélèvement pour chaque commune) ; drapeaux vrai/faux d'après les codes C/N ; code S isolé dans `conclusion_s` |
| `fait_analyse_limite` | une analyse d'un paramètre avec limite de qualité | RESULT : `referenceprel`, `cdparametresiseeaux`, `valtraduite`, `limitequal` | Seulement les lignes où `limitequal` est renseignée ; le format exact de `limitequal` (texte avec unité ?) sera vérifié en phase 4 |
| `dim_date` | un jour | calculée | Saison : été = juin à septembre, hiver = décembre à mars (hypothèse H4) |
| `dim_reseau` | un réseau de distribution | DIS_COM_UDI : `cdreseau`, `nomreseau` ; calculs | `population_desservie` = K6 ; `dans_portefeuille` = au moins une commune desservie en Occitanie, Nouvelle-Aquitaine ou Auvergne-Rhône-Alpes ; `region_principale` = région où le réseau dessert le plus d'habitants (validé le 29/12/2026) |
| `dim_commune` | une commune INSEE | INSEE : `COM`, `Commune`, `DEP`, `REG`, `PMUN` | Arrondissements de Paris, Lyon, Marseille regroupés ; communes déléguées rattachées à leur commune nouvelle |
| `dim_parametre` | un paramètre analysé | RESULT : `cdparametresiseeaux`, `libmajparametre` | `famille` (bactéries, pesticides, nitrates, métaux, PFAS, autres) : règle de classement à construire en phase 4 |
| `pont_reseau_commune` | un couple réseau × commune | DIS_COM_UDI : `cdreseau`, `inseecommune` | `poids_population` = 1 ÷ nombre de réseaux desservant la commune (répartition à parts égales, voir dictionnaire des KPI) |

### La table pont, expliquée simplement

Un réseau dessert plusieurs communes, et une commune peut être desservie par plusieurs réseaux : c'est une relation « plusieurs à plusieurs ». Comme pour une colocation où chaque colocataire paie sa part du loyer, chaque réseau reçoit une **part** de la population de la commune (le `poids_population`). Ainsi, la somme des parts redonne exactement la population de la commune, sans double comptage (test R06).

## 4. Conventions

| Sujet | Règle | Exemple |
|---|---|---|
| Noms de tables | minuscules, mots séparés par `_`, préfixe de rôle | `fait_prelevement`, `dim_reseau`, `pont_reseau_commune` |
| Noms de colonnes | minuscules, `_`, en français, sans accent | `population_desservie`, `nc_sanitaire` |
| Clés | code métier quand il est stable (`cd_reseau`, `code_insee`) ; date au format entier AAAAMMJJ (`date_key`) | `20250314` |
| Drapeaux vrai/faux | préfixe `nc_` pour une non-conformité | `nc_bacterio_limite` |
| Fichiers Parquet | `<couche>/<table>.parquet` | `marts/fait_prelevement.parquet` |
| Scripts | numérotés dans l'ordre d'exécution | `03_telecharger.py`, `04_staging.py` |
| Chemins et années | jamais écrits dans le code : lus dans `src/config.py` ou en argument | `--annees 2023 2024 2025` |
| Projet GCP / dataset | `p07-qualite-eau` / `eau_marts`, région UE | |
| Commits | un commit par livrable, message « Phase X : … » | `Phase 4 : ingestion et staging` |

## 5. Organisation du code (prévue)

```
07-qualite-eau-potable/src/
├── config.py               ← chemins, années, régions du portefeuille
├── 01_audit_echantillon.py ← phase 1 (publié)
├── 02_test_jointures.py    ← phase 1 (publié)
├── 03_telecharger.py       ← ingestion : téléchargement + décompression → raw
├── 04_staging.py           ← nettoyage → staging (Parquet)
├── 05_marts.py             ← construction de l'étoile → marts (Parquet)
├── 06_tests_qualite.py     ← tests R01 à R07
├── 07_charger_bigquery.py  ← chargement des marts dans BigQuery
└── sql/
    ├── kpi_*.sql           ← vues des indicateurs
    └── controle_*.sql      ← requêtes de vérification « par deux chemins »
```

## 6. Tests de qualité par couche

| Couche | Ce qu'on vérifie | Tests du plan de recette |
|---|---|---|
| raw → staging | volumes par année, aucun prélèvement en double, codes conformité autorisés | R01, R02, R04 |
| staging → marts | aucune analyse orpheline, population rattachée ≥ 99 %, pas de double comptage | R03, R05, R06 |
| marts | réseaux de moins de 12 prélèvements exclus du score | R07 |
| BigQuery → Power BI | chaque chiffre affiché = résultat de la requête de contrôle | R08 à R20 |

## 7. Points à confirmer en phase 4

- Un prélèvement est-il toujours rattaché à un seul réseau (`cdreseau`) ?
- Format exact de `limitequal` et de `valtraduite` (texte, nombre, unité séparée ?).
- Règle de classement des paramètres en familles.
- Volumes réels des deux tables de faits et taille dans BigQuery.
