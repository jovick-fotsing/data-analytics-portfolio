# Architecture technique

> Version 1.1 — 30/12/2026 (v1.0 validée le 29/12 ; v1.1 : grain prélèvement × réseau, `fait_depassement` et `agg_analyses_limite` à la place de `fait_analyse_limite`, volumes mesurés). Références : `docs/fonctionnel/03-dictionnaire-kpi.md` (indicateurs K1 à K15), `docs/fonctionnel/06-plan-de-recette.md` (tests R01 à R20).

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

## 3. Modèle de données : une constellation

Deux tables de faits et une table d'agrégats partagent les mêmes dimensions. Volumes mesurés le 30/12/2026 sur 2023-2025.

| Table | Grain (une ligne =) | Sert à | Lignes |
|---|---|---|---|
| `fait_prelevement` | un prélèvement × un réseau | K1 à K9, K11 à K13 ; hypothèses H1, H3, H4, H5 | 1 229 865 (879 474 prélèvements distincts) |
| `fait_depassement` | une analyse qui dépasse une **limite de qualité** × un réseau | paramètres en cause par réseau ; hypothèse H2 | 89 099 |
| `agg_analyses_limite` | un paramètre × une région × un mois : nombre d'analyses avec limite, nombre de dépassements | K10 (taux de dépassement par paramètre), K14, K15 | 239 825 |

**Pourquoi « prélèvement × réseau » ?** La documentation officielle précise que les résultats sont rapportés à chaque réseau (UDI), même quand le prélèvement est fait en amont (station de traitement, captage) : un prélèvement à l'usine vaut pour tous les réseaux qu'elle alimente. 18,7 % des prélèvements sont ainsi rattachés à plusieurs réseaux. Les indicateurs par réseau utilisent toutes les lignes ; les totaux (France, région, portefeuille) comptent les **prélèvements distincts** (`DISTINCTCOUNT` / `COUNT(DISTINCT …)`).

**Pourquoi pas une table « une ligne par analyse » ?** Version 1.0 de ce document prévoyait `fait_analyse_limite` (toutes les analyses avec limite). La mesure a donné 20,9 millions d'analyses sur 3 ans, au lieu des « quelques millions » estimés : trop lourd pour le BigQuery gratuit (10 GiB à vie, tables rechargées tous les 60 jours) alors qu'aucun indicateur n'a besoin du détail des analyses conformes. Elle est remplacée par le détail des seuls dépassements et par une table d'agrégats. Les analyses conformes restent disponibles dans la couche staging, en local.

```mermaid
erDiagram
    dim_date ||--o{ fait_prelevement : "date_key"
    dim_reseau ||--o{ fait_prelevement : "cd_reseau"
    dim_date ||--o{ fait_depassement : "date_key"
    dim_reseau ||--o{ fait_depassement : "cd_reseau"
    dim_parametre ||--o{ fait_depassement : "cd_parametre"
    dim_parametre ||--o{ agg_analyses_limite : "cd_parametre"
    dim_reseau ||--o{ pont_reseau_commune : "cd_reseau"
    dim_commune ||--o{ pont_reseau_commune : "code_insee"

    fait_prelevement {
        string reference_prel
        string cd_reseau FK
        int date_key FK
        bool mesure_bacterio
        bool mesure_chimique
        bool nc_bacterio_limite
        bool nc_chimique_limite
        bool nc_chimique_derogation
        bool nc_sanitaire
        bool nc_fonctionnement
        bool preleve_en_amont
    }
    fait_depassement {
        string reference_prel
        string cd_reseau FK
        int date_key FK
        string cd_parametre FK
        float valeur
        float limite_min
        float limite_max
        string unite
    }
    agg_analyses_limite {
        string cd_parametre FK
        string region_code
        string annee_mois
        int nb_analyses
        int nb_depassements
        bool dans_portefeuille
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
        string region_code
        bool dans_portefeuille
        int nb_prelevements
        bool donnees_suffisantes
    }
    dim_commune {
        string code_insee PK
        string nom_commune
        string departement
        string region_code
        int population
    }
    dim_parametre {
        string cd_parametre PK
        string libelle
        string unite
        string famille
    }
    pont_reseau_commune {
        int annee
        string cd_reseau FK
        string code_insee FK
        float poids_population
    }
```

### Rôle de chaque table

| Table | Une ligne = | Colonnes source | Règles de gestion |
|---|---|---|---|
| `fait_prelevement` | un prélèvement × un réseau | PLV : `referenceprel`, `cdreseau`, `dateprel`, `cdreseauamont`, colonnes `plvconformite*` | Drapeaux vrai/faux d'après les codes : C conforme, N non conforme, **D (dérogation) compté non conforme** avec drapeau séparé, **S = sans objet** (paramètre non mesuré, exclu des taux) ; doublons prélèvement × réseau mis en quarantaine (4 lignes en 2025) |
| `fait_depassement` | une analyse au-delà de sa limite × un réseau | RESULT : `referenceprel`, `cdparametresiseeaux`, `valtraduite`, `limitequal`, `referenceanl` | `limitequal` (texte, ex. « <=0,1 µg/L ») découpé en minimum, maximum et unité ; dépassement si valeur > maximum ou < minimum ; 0 incohérence d'unité constatée |
| `agg_analyses_limite` | un paramètre × une région × un mois | calculée depuis RESULT et `dim_reseau` | Une analyse compte une fois par région, même si elle concerne plusieurs réseaux de la région ; les 18 réseaux sans région n'y figurent pas |
| `dim_date` | un jour | calculée | Saison : été = juin à septembre, hiver = décembre à mars (hypothèse H4) |
| `dim_reseau` | un réseau | COM_UDI, PLV, calculs | Population desservie = somme des parts (dernière année connue) ; région principale = région où le réseau dessert le plus d'habitants, sinon région du département gestionnaire (31 réseaux) ; 18 réseaux sans région |
| `dim_commune` | une commune INSEE | INSEE : `COM`, `Commune`, `DEP`, `REG`, `PMUN` | Arrondissements de Paris, Lyon, Marseille regroupés ; 105 communes du fichier eau absentes de l'INSEE (0,3 %), listées en quarantaine |
| `dim_parametre` | un paramètre | RESULT : `cdparametresiseeaux`, `cdparametre`, `libminparametre` | Famille par règles (mots entiers, sans accents, unité, seuil de 0,1 µg/L pour les pesticides) relues à la main : 5 erreurs corrigées en v2 |
| `pont_reseau_commune` | une année × un réseau × une commune | COM_UDI | `poids_population` = 1 ÷ nombre de réseaux desservant la commune cette année-là |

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

## 5. Organisation du code

| Script | Rôle | Durée mesurée |
|---|---|---|
| `config.py` | tous les réglages : dossiers, années, régions, règles métier | — |
| `03_telecharger.py` | interroge l'API data.gouv.fr, télécharge, vérifie l'empreinte sha1, décompresse dans `raw/<année>/`, tient un manifeste | ~1 min (3 ZIP de ~290 Mo) |
| `03b_inspecter_fichiers.py` | profilage : colonnes, codes réels, formats (ne modifie rien) | ~2 min |
| `04_staging.py` | CSV → Parquet propre (`staging/`) | ~6 min (6,3 Go de CSV → 0,24 Go) |
| `05_marts.py` | construction de la constellation (`marts/`), quarantaine | ~6 min (12,6 Mo) |
| `06_tests_qualite.py` | tests R01 à R08, code retour 1 en cas d'échec | < 1 min |
| `07_charger_bigquery.py` | chargement des marts dans BigQuery, contrôle du nombre de lignes, suivi du volume | ~1 min (90,2 Mo dans BigQuery) |
| `sql/*.sql` + `08_creer_vues.py` | 6 vues des indicateurs (K1 à K13) ; contrôle SQL / Python des prélèvements par année | ~1 min |

## 6. Tests de qualité par couche

| Couche | Ce qu'on vérifie | Tests du plan de recette |
|---|---|---|
| raw → staging | volumes par année, aucun prélèvement en double, codes conformité autorisés | R01, R02, R04 |
| staging → marts | aucune analyse orpheline, population rattachée ≥ 99 %, pas de double comptage | R03, R05, R06 |
| marts | réseaux de moins de 12 prélèvements exclus du score | R07 |
| BigQuery → Power BI | chaque chiffre affiché = résultat de la requête de contrôle | R08 à R20 |

## 7. Points confirmés en phase 4

| Question ouverte en phase 3 | Réponse (inspection et documentation officielle) |
|---|---|
| Un prélèvement est-il rattaché à un seul réseau ? | Non : 164 822 prélèvements sur 879 474 (18,7 %) le sont à plusieurs, car les résultats d'un prélèvement en amont valent pour chaque réseau alimenté |
| Format de `valtraduite`, `limitequal` | `valtraduite` toujours numérique (« <0,05 » → 0) ; `limitequal` et `refqual` en texte (« <=0,1 µg/L », « >=6,5 et <=9 unité pH »), virgule ou point décimal, 0 texte illisible |
| Codes de conformité | C, N, S (sans objet : paramètre non mesuré), D (conforme sous dérogation, chimie seulement) |
| Volumes | ≈ 293 000 prélèvements et ≈ 12,7 millions d'analyses par an, dont ≈ 55 % avec une limite de qualité |
