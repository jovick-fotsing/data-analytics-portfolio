# Registre des anomalies — NeoBorne

> Le kit contient volontairement « une trentaine de types de défauts ».
> Ce fichier les recense au fil de l'eau. Il deviendra la section
> **Qualité des données** du README — la plus convaincante du projet,
> parce qu'elle prouve qu'on a regardé les données au lieu de les charger.
>
> Règle : rien ne se corrige à la main. Chaque anomalie reçoit une **règle**
> appliquée dans le pipeline, à la **couche** indiquée.

**Statuts :** `à confirmer` = annoncée par le cours, pas encore vue dans les données ·
`confirmée` = constatée moi-même · `traitée` = règle écrite dans le pipeline

---

## A. Anomalies confirmées par moi

| # | Source | Anomalie | Comment repérée | Couche | Règle appliquée |
|---|---|---|---|---|---|
| A1 | `points_de_charge.csv` → `bronze_points` | **Casse incohérente sur `constructeur`** : 8 valeurs distinctes pour 4 constructeurs réels. Chaque constructeur a une variante en MAJUSCULES minoritaire. | `GROUP BY constructeur` sur `dbo.bronze_points` (2026-11-21) | silver | ✅ **traitée (4.2)** — table de correspondance `MAJUSCULE → libellé officiel`, pas `initcap()` qui casserait `EkoCharge`. **Preuve : 4 constructeurs, 1 045 lignes conservées** |
| A4 | `sessions_2024.csv` + `sessions_2025.csv` → `bronze_sessions` | **3 083 lignes en excès sur `session_id`** : 388 600 lignes chargées pour 385 517 `session_id` distincts (0,79 %) | `COUNT(*)` vs `COUNT(DISTINCT session_id)` sur `dbo.bronze_sessions` (2026-11-22) | silver | ✅ **traitée (4.2)** — `Window.partitionBy("session_id").orderBy(desc("date_chargement"))` + `row_number() = 1` : on garde le chargement le plus récent. **Preuve : 388 600 → 385 517** |
| A5 | `prix_spot_electricite.parquet` → `bronze_prix_spot` | **70 heures manquantes** dans la série horaire : 18 218 lignes pour 18 288 heures attendues sur 2024-01-01 → 2026-01-31 (0,38 %). Aucun doublon, une seule zone (`FR`). | `COUNT(*)`, `COUNT(DISTINCT horodatage_utc)`, `MIN`/`MAX` sur `dbo.bronze_prix_spot` (2026-11-22) | silver | à écrire — combler par interpolation ou marquer la marge comme non calculable |
| A6 | `tarifs_offres.xlsx`, onglet *Objectifs 2026* → `bronze_objectifs` | **3 écritures différentes dans la même colonne `objectif_ca_mois_eur`** : `185 000 €` et `24 000 €` (séparateur de milliers + symbole), contre `112000`, `61000`, `19500` (nombre brut). Saisie manuelle par la direction. | `SELECT type_site, objectif_ca_mois_eur FROM dbo.bronze_objectifs` (2026-11-26) | silver | à écrire — retirer espaces **et espaces insécables** puis le `€`, convertir, quarantaine sur échec |
| A7 | `stations.geojson` → `bronze_stations` | **182 lignes chargées contre 180 stations annoncées** par le README du kit. | `ecrire_bronze` a affiché `bronze_stations : 182 lignes, 16 colonnes` (2026-12-06) | gold | ✅ **résolue (15/12/2026)** — cause trouvée dans `stations.geojson` : **182 features, 180 `station_id` distincts**. Deux stations figurent deux fois, la seconde avec le suffixe ` (renommée)` : `ST-0016` NeoBorne Paris Hôtel Aéroport et `ST-0031` NeoBorne Caen Hôtel Centre. Règle : `ROW_NUMBER() OVER (PARTITION BY station_id ORDER BY _date_chargement DESC, nom DESC)` → on garde la version renommée. |
| A8 | `points_de_charge.csv` → `bronze_points` | **103 dates d'installation perdues au silver** : le contrôle `dates_vides` du notebook `NB_Silver_Points` renvoie **103** là où le cours attend **0** (9,9 % des 1 045 bornes). Soit la source est réellement vide sur ces lignes, soit un format de date supplémentaire n'est pas couvert par le parseur. À trancher avant le module 5 : `silver_points.date_installation` alimente l'ancienneté du parc. | Contrôle du notebook `NB_Silver_Points` (2026-12-15, 01h48) | silver | ✅ **traitée (4.2)** — cause trouvée : un **4ᵉ format**, `01/02/2023 00:00`. Le regex du cours exigeait `$` après l'année. Correction : retirer les `$` et `substring(d, 1, 10)` avant conversion. **Preuve : `dates_vides` 103 → 0** |

| A9 | `stations.geojson` → `bronze_stations` | **2 stations ont latitude et longitude inversées** à la source : `ST-0126` NeoBorne Lille Les Portes et `ST-0169` NeoBorne Paris Grand Ouest. Leurs coordonnées GeoJSON sont `[50.639, 3.098]` et `[48.780, 2.389]` : le GeoJSON écrit **longitude d'abord**, donc ces deux-là ont une latitude de 3,1° et 2,4° — en plein golfe de Guinée. | Lecture directe de `stations.geojson` (2026-12-15) | gold | ✅ **traitée (5.2)** — `CASE WHEN latitude < 30 THEN longitude ELSE latitude END` et symétriquement. Seuil à 30° : la France métropolitaine est entre 41° et 51°, aucune station légitime ne peut être en dessous. |

**Détail chiffré de A1**

| Constructeur réel | Forme canonique | Forme parasite | Total | Lignes polluées |
|---|---|---|---|---|
| Amperio | `Amperio` 186 | `AMPERIO` 8 | 194 | 8 |
| EkoCharge | `EkoCharge` 239 | `EKOCHARGE` 3 | 242 | 3 |
| Nordwatt | `Nordwatt` 241 | `NORDWATT` 4 | 245 | 4 |
| Voltaris | `Voltaris` 354 | `VOLTARIS` 10 | 364 | 10 |
| **Total** | | | **1 045** | **25 (2,4 %)** |

Les 8 valeurs totalisent exactement 1 045 : il n'y a donc **ni valeur nulle, ni autre variante** d'orthographe.

**Impact si non corrigé :** un `GROUP BY constructeur` renvoie 8 catégories au lieu de 4.
Dans Power BI, le slicer affiche 8 entrées et la part de marché de Voltaris tombe à
354/1045 = 33,9 % au lieu de 364/1045 = 34,8 %. Faux sans jamais lever d'erreur.

**Subtilité de la règle :** `UPPER()` ou `LOWER()` ne suffisent pas, car la forme
d'affichage attendue est en casse mixte (`EkoCharge`, pas `Ekocharge` ni `EKOCHARGE`).
Il faut **normaliser la clé de rapprochement** (`UPPER(TRIM(constructeur))`) et
**rattacher un libellé canonique** par table de correspondance.

| A2 | `bronze_points` | **Toutes les colonnes chargées en texte** (`varchar`), y compris `puissance_kw` et `prix_achat_ht_eur`. Valeurs mixtes : `7,4` avec virgule décimale, `22` et `50` sans. | Aperçu des données de `bronze_points` (2026-11-21) | silver | à écrire — remplacer `,` par `.` puis `CAST` en décimal |
| A3 | `bronze_points` | **`date_mise_en_service` en plusieurs formats** dans la même colonne : `13/06/2022` et `15/06/2022 00:00` constatés. Le cours en annonce deux autres (`15-06-2022 00:00` avec tirets, `2022-04-16` ISO) : non vus dans les 18 premières lignes, à vérifier sur les 1 045. | Aperçu des données de `bronze_points` (2026-11-21) | silver | à écrire — détecter le format puis parser, pas de conversion unique |

**Note sur A2 :** le chargement sans code n'infère aucun type — tout arrive en texte.
C'est conforme à la règle du bronze (« tel que reçu ») et ce n'est donc pas un défaut
en soi. En revanche la **virgule décimale** empêcherait de toute façon un typage
numérique automatique : c'est elle qu'il faudra traiter en silver.

---

**Détail de A4**

| Mesure | Valeur |
|---|---|
| Lignes chargées | 388 600 |
| `session_id` distincts | 385 517 |
| **Lignes en excès** | **3 083** (0,79 %) |

Attention à la formulation : 3 083 est le nombre de **lignes en excès**, pas le nombre
de sessions dupliquées. Une session présente trois fois compte pour deux lignes en excès.

Le cours annonce 1 263 doublons pour la seule année 2024 — le reste viendrait donc de 2025.
À vérifier en découpant sur le préfixe de `session_id` (`SES-24…` / `SES-25…`).

Les doublons sont décrits comme identiques **ligne pour ligne** (ex. `SES-2401-0006129`).

---

**Détail de A5**

| Mesure | Valeur |
|---|---|
| Période couverte | 2024-01-01 00:00 → **2026-01-31 23:00** UTC |
| Heures attendues | 8 784 (2024) + 8 760 (2025) + 744 (janv. 2026) = **18 288** |
| Lignes présentes | 18 218 |
| `horodatage_utc` distincts | 18 218 → **aucun doublon** |
| Zones | 1 (`FR`) |
| **Heures manquantes** | **70** (0,38 %) |

Trou constaté à l'œil dès la première journée : le **2024-01-01 05:00 UTC** est absent
(la série passe de 04:00 à 06:00).

**Impact métier direct.** Une session de recharge démarrée pendant une de ces 70 heures
n'a **aucun prix d'achat** à joindre. Le calcul de marge du module 5 produira un NULL
silencieux, ou pire, une marge faussement égale au chiffre d'affaires si la jointure
est mal écrite. À traiter explicitement en silver : interpoler sur l'heure précédente,
ou marquer ces sessions comme marge non calculable. Ne jamais laisser le NULL circuler
jusqu'au gold sans décision.

**Observation utile :** la série va jusqu'au 31 janvier 2026, au-delà des sessions
2024-2025. Elle couvre donc déjà la livraison `sessions_2026_01.csv` du chapitre 2.6 —
pas besoin de recharger les prix spot pour le chargement incrémental.

---

**Détail de A6**

| type_site | objectif_ca_mois_eur | Forme |
|---|---|---|
| Aire d'autoroute | `185 000 €` | séparateur + symbole |
| Centre commercial | `112000` | brut |
| Parking urbain | `61000` | brut |
| Hôtel | `19500` | brut |
| Site entreprise | `24 000 €` | séparateur + symbole |

**⚠️ Piège de la règle silver.** L'espace dans `185 000` provient d'un formatage Excel
français : c'est très probablement un **espace insécable** (U+00A0), pas un espace
ordinaire. Un `REPLACE(x, ' ', '')` avec un espace normal ne l'enlèvera pas, la
conversion échouera, et la valeur partira en quarantaine sans raison apparente.
À traiter explicitement : retirer `CHAR(160)` **et** `CHAR(32)`, puis le `€`.

**Contrôle passé, et c'est l'essentiel ici.** Les deux valeurs à risque sont présentes
en texte dans la table. Le danger du chapitre était de perdre `185 000 €` — l'objectif
le plus élevé de NeoBorne — par une conversion automatique de type. Il ne s'est pas
produit : toutes les colonnes ont été forcées en Texte avant écriture.

---

### Contrôles passés sans anomalie — à conserver aussi

| Contrôle | Résultat | Verdict |
|---|---|---|
| Nombre de lignes `bronze_points` | 1 045 | conforme au kit (1 045 points de charge) — chargement complet |
| Unicité de `point_id` | 1 045 lignes / 1 045 `point_id` distincts | **aucun doublon** — la clé est saine |
| Lisibilité de `point_id` (BOM) | `COUNT(DISTINCT point_id)` s'exécute sans erreur | **pas de BOM collé au nom de colonne** — le contrôle 2 l'a prouvé sans qu'on le cherche |

---

## E. Observations techniques utiles

| Observation | Preuve | Pourquoi ça compte |
|---|---|---|
| **Une conversion de type ratée dans Power Query *efface* la donnée** | Passer `objectif_ca_mois_eur` en nombre transforme `185 000 €` en erreur, et une erreur n'arrive jamais dans la table sous sa forme d'origine : la valeur disparaît. | Contraire à SQL, qui lève une erreur bloquante. Ici la perte est **silencieuse** : aucun message dans le rapport final, juste un objectif manquant. Le garde-fou est l'indicateur **Qualité de colonne** (valides / erreurs / vides) : en bronze, on exige 0 % d'erreur. |
| **Le Parquet transporte ses types, le CSV non** | `bronze_prix_spot` (Parquet) : `horodatage_utc` en date/heure, `prix_eur_mwh` en numérique. `bronze_points` et `bronze_sessions` (CSV) : **toutes** les colonnes en texte. | Explique concrètement pourquoi le Parquet est le format standard en analytique : le schéma est embarqué dans le fichier. Argument bien plus convaincant qu'une définition théorique. |
| **Le point de terminaison SQL de Fabric est sensible à la casse** | Le `GROUP BY constructeur` a renvoyé **8 groupes** en séparant `AMPERIO` de `Amperio`. Avec une collation insensible à la casse, il en aurait renvoyé 4. | Contre-intuitif pour qui vient de SQL Server on-premise, souvent configuré en insensible à la casse. Conséquence directe : `WHERE constructeur = 'amperio'` ne renvoie **rien**. À savoir avant d'écrire le moindre filtre. |

Un contrôle négatif est un résultat : il prouve que la vérification a eu lieu.
Les doublons annoncés par le cours (1 263) sont dans les **sessions**, pas dans le référentiel.


---

## B. Anomalies annoncées par le cours — à confirmer

### Référentiel

| Source | Anomalie | Couche | Statut |
|---|---|---|---|
| `points_de_charge.csv` | Séparateur `;` et non `,` (export Excel français) | ingestion | à confirmer |
| `points_de_charge.csv` | ~~Virgule décimale~~ → **confirmée, voir A2** | silver | confirmée |
| `points_de_charge.csv` | ~~Formats de date multiples~~ → **partiellement confirmée, voir A3** | silver | confirmée |
| `points_de_charge.csv` | ~~BOM UTF-8~~ → **non confirmée**, `point_id` est interrogeable | — | écartée |
| `points_de_charge.csv` | ~~Constructeurs en double casse~~ → **confirmée, voir A1** | silver | confirmée |
| `stations.geojson` | Adresse imbriquée (`adresse.ville`, `adresse.code_postal`) → à aplatir | silver | à confirmer |
| `stations.geojson` | `puissance_max` stockée avec son unité (`150 kW`) → texte, pas nombre | silver | à confirmer |
| `stations.geojson` | Ordre GeoJSON : **longitude d'abord**, latitude ensuite | silver | à confirmer |

### Transactions

| Source | Anomalie | Couche | Statut |
|---|---|---|---|
| `sessions_2024.csv` | ~~1 263 doublons~~ → **confirmée au global, voir A4** (3 083 lignes en excès sur 2024+2025) | silver | confirmée |
| `sessions_2024.csv` | Heures en **UTC sans le dire** (pas d'indication de fuseau) | silver | à confirmer |
| `sessions_2025.csv` | Heures en **heure de Paris avec offset** `+01:00` | silver | à confirmer |
| 2024 vs 2025 | **Changement de convention entre les deux années** — mélanger les deux décale toutes les sessions 2024 d'une à deux heures et fausse les heures pleines / creuses | silver | à confirmer |
| sessions | Énergie **négative** (ex. `-12 kWh`) → quarantaine, pas suppression | silver | à confirmer |
| sessions | Énergie **supérieure à la capacité batterie** du véhicule (400 kWh sur une Zoe de 52 kWh) → physiquement impossible | silver | à confirmer |
| sessions | `badge_id` vide quand `mode_paiement = CB` (client sans abonnement) — normal, pas un défaut | — | à confirmer |
| sessions | `statut` ≠ `Terminée` (`Interrompue`, `Échec démarrage`) → énergie nulle ou partielle | silver | à confirmer |

### Abonnés, tarifs, maintenance

| Source | Anomalie | Couche | Statut |
|---|---|---|---|
| `abonnes` (API) | **Codes postaux à 4 chiffres** : le zéro initial a disparu (`06000` → `6000`) | silver | à confirmer |
| `abonnes` (API) | **Emails avec majuscules ou espaces** parasites | silver | à confirmer |
| `abonnes` (API) | Abonnés **sans véhicule** (`vehicule` = null → colonnes `vehicule_*` vides) | silver | à confirmer |
| `stations.geojson` | **3 stations sans géométrie** → longitude/latitude vides (annoncé par le cours) | silver | à confirmer |
| `interventions_maintenance.xml` | **Deux conventions selon le prestataire** : sous-traitant → `01/01/2024 13:25`, `735,85 €`, devise vide ; interne → `2024-01-01T08:27:00`, `632.97`, `EUR` | silver | à confirmer |
| `abonnes_page_NNN.json` | `vehicule` peut être `null` (abonné sans véhicule déclaré) | silver | à confirmer |
| `abonnes_page_NNN.json` | `historique_offres` = liste d'objets imbriqués → à aplatir ou historiser (SCD2) | silver | à confirmer |
| `abonnes_page_NNN.json` | `badges` = liste (une flotte peut avoir plusieurs badges pour un seul abonné) | silver | à confirmer |
| `tarifs_offres.xlsx` | ~~Tableaux ne commençant pas en ligne 1~~ → **confirmée**, traitée par `Table.Skip` conditionnel (voir architecture) | ingestion | traitée |
| `tarifs_offres.xlsx` | ~~Onglet *Objectifs 2026* hétérogène~~ → **confirmée, voir A6** | silver | confirmée |
| `tarifs_offres.xlsx` | Grille tarifaire **historisée** : `date_fin_validite` vide = tarif en vigueur | gold | à confirmer |
| `interventions_maintenance.xml` | `cout` en texte avec virgule décimale et symbole (`735,85 €`) — le dictionnaire lui-même annonce « décimal **ou texte** » | silver | à confirmer |
| `interventions_maintenance.xml` | `cloture` vide = intervention **en cours**, pas donnée manquante | silver | à confirmer |
| tous | **Clés orphelines** : des clés qui ne correspondent à rien dans la table liée | silver | à confirmer |

---

## C. Pièges de modélisation — pas des anomalies

Ce ne sont pas des défauts de données : ce sont des erreurs d'interprétation
qui donnent des résultats faux sans jamais lever d'erreur. Les plus dangereux.

| Piège | Pourquoi c'est faux | La bonne règle |
|---|---|---|
| Confondre badge et abonné | `BDG-004411-1` est un **badge**. Une flotte d'entreprise peut en avoir 5 pour un seul abonné. | Retrouver le badge dans la liste `badges` de l'abonné pour obtenir `id_abonne` |
| Rattacher la météo au client | Un client qui habite Poitiers peut charger sur l'autoroute près de Montpellier | La météo se rattache à la **station**, jamais au client |
| Joindre le prix spot sur l'heure locale | Le prix spot est en **UTC**. Une session commencée le 1er janvier à 0 h 42 à Paris utilise le prix du 31 décembre à 23 h UTC. | Convertir en UTC avant de joindre. Décalage : 1 h en hiver, 2 h en été |
| Prendre un prix spot négatif pour une erreur | Les prix de gros **peuvent réellement être négatifs** (surproduction) — le dictionnaire le signale | Ne pas filtrer : c'est une vraie valeur de marché |
| Confondre kW et kWh | Le kW est une **puissance** (débit), le kWh une **quantité** (ce qui est vendu) | Une borne de 50 kW pendant 30 min délivre au maximum 25 kWh |

---

## D. Problèmes d'outillage — pas des anomalies de données

| Chapitre | Problème | Solution retenue |
|---|---|---|
| 2.1 | « Charger dans des tables » refuse les chemins contenant `=` (HTTP 400 BadRequest), alors que `date_chargement=AAAA-MM-JJ` est la convention Hive attendue par Spark **et par les notebooks des chapitres 2.4 et 2.6** | Charger via un chemin simple, puis ranger le fichier dans le dossier partitionné. Ne **jamais** renommer le dossier sans `=` : le glob du notebook 2.4 ne trouve alors plus rien et écrit une table vide **sans lever d'erreur** |
| 2.2 | **Découverte de partitions** : `PartitionDiscoveryWithInvalidPartitionRootPath` sur l'activité `Charger_bronze_sessions`, malgré une configuration identique au cours (`raw/sessions`, DelimitedText, mappage vide). Testé avec `raw/sessions` et `Files/raw/sessions`, suppression d'un dossier parasite `2026-11-22` : sans effet. | **Découverte de partitions désactivée.** `date_chargement` alimentée par une colonne supplémentaire valant `@variables('v.date')`. Même résultat, source de vérité unique. |
| 2.2 | **Colonnes supplémentaires non écrites (uniquement sur `Charger_bronze_sessions`)** — la même configuration fonctionne sur `Charger_marche_energie`, où `_fichier_source` et `date_chargement` sont bien écrites. Donc : `_fichier_source` et `date_chargement` absentes de `bronze_sessions` (10 colonnes au lieu de 12), malgré une configuration conforme (lignes cochées, mappage vide). Cause non identifiée. | **Contourné, non résolu.** Sans impact aval : `lire_bronze()` au module 4 ajoute ces colonnes si absentes, et `NB_Merge_Bronze` au 2.6 les recrée avec `.withColumn()`. Arbitrage temps/valeur assumé. |

---

## D-bis. Nommage des objets produits par les outils visuels

Troisième incident de nommage du projet, tous de la même famille : **une table
produite par un outil visuel porte le nom que l'outil a choisi, pas celui que la
suite du projet attend** — et ça ne casse que plusieurs chapitres plus loin.

| Produit par | Nom obtenu | Nom attendu en aval | Detecte au | Consequence si non corrige |
|---|---|---|---|---|
| Pipeline `PL_Ingestion` | `bronze_marche_energie` | `bronze_prix_spot` | 2026-11-22, avant usage | La procedure gold du 5.2 ne trouve pas la table |
| Dataflow Gen2 `DF_Tarifs` | `bronze_grille` | `bronze_grille_tarifaire` | 2026-12-15, au 4.4 | `NB_Silver_Historique` (4.4 **et** 6.1) echoue |
| Dataflow Gen2 `DF_Tarifs` | `bronze_heures` | `bronze_heures_creuses` | 2026-12-15 | **Aucune** — aucun code en aval ne l'utilise |

**Correction retenue pour `bronze_grille`** : ne pas modifier le notebook (il faudrait
recommencer au module 6), mais **creer la table sous le nom canonique** — une copie
Delta de 36 lignes. Tout le code en aval tourne alors sans modification.

```python
g = spark.table("LH_Bronze.dbo.bronze_grille")
(g.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
  .saveAsTable("LH_Bronze.dbo.bronze_grille_tarifaire"))
```

**Methode de detection, applicable a tout projet :** avant d'ecrire du code qui lit une
table, verifier le nom reellement produit (`grep` du nom attendu dans tout le code en
aval, puis comparaison avec l'explorateur). Trente secondes contre un echec trois
chapitres plus tard.

## F. Anomalies → règles silver (module 4)

Le tableau qui fait la valeur du projet : chaque anomalie constatée, la règle
qui la traite, et la preuve que ça marche.

### A1 — casse des constructeurs → table de correspondance

Le réflexe `initcap()` **casserait** `EkoCharge` en `Ekocharge` : on créerait une
5e variante au lieu d'en supprimer 4. D'où une table de correspondance explicite.

```python
officiels = {"AMPERIO": "Amperio", "EKOCHARGE": "EkoCharge",
             "NORDWATT": "Nordwatt", "VOLTARIS": "Voltaris"}
correspondance = F.create_map(*[F.lit(x) for kv in officiels.items() for x in kv])
points = points.withColumn("constructeur", correspondance[F.upper(F.trim("constructeur"))])
```

**Preuve attendue :** 4 constructeurs au lieu de 8 — Voltaris 364, Nordwatt 245,
EkoCharge 242, Amperio 194. Exactement les totaux mesurés au chapitre 2.1.

### A2 — virgule décimale → remplacement puis cast

```python
def nombre(col):
    return F.regexp_replace(F.col(col), ",", ".").cast("double")
```
Appliquée à `puissance_kw` et `prix_achat_ht_eur` (1 045 lignes concernées).
**Preuve :** `prix_achat_ht_eur` totalise 29 086 282,63 €.

### A3 — trois formats de date → détection par expression régulière

Reconnaître le format **avant** de parser, plutôt que d'essayer au hasard : Spark
peut lever une erreur quand un texte ressemble à un autre format que celui demandé.

```python
d = F.col("date_mise_en_service")
date_propre = (F.when(d.rlike(r"^\d{4}-\d{2}-\d{2}$"),  F.to_date(d, "yyyy-MM-dd"))
                .when(d.rlike(r"^\d{2}/\d{2}/\d{4}$"),  F.to_date(d, "dd/MM/yyyy"))
                .when(d.rlike(r"^\d{2}-\d{2}-\d{4}"),   F.to_date(F.substring(d, 1, 10), "dd-MM-yyyy")))
```
Volumes : 628 en ISO, 314 en `jj/mm/aaaa`, 103 en `jj-mm-aaaa hh:mm`.
**Preuve :** 0 date vide après conversion.

### A4 — doublons sessions → fenêtre + rang

`dropDuplicates(["session_id"])` suffirait ici (les 3 083 doublons sont stricts),
mais le motif retenu est celui qui marche **aussi** quand les lignes diffèrent :

```python
w = Window.partitionBy("session_id").orderBy(F.desc("date_chargement"))
sessions = bronze.withColumn("rang", F.row_number().over(w)).filter("rang = 1").drop("rang")
```
C'est l'équivalent PySpark du `arg_max` KQL du chapitre 3.3.

### Nouvelle — deux fuseaux horaires dans une même colonne

Le système source a changé de format au 01/01/2025 : 2024 est en **UTC sans le dire**,
2025 et 2026 en **heure de Paris avec décalage** (`+01:00` / `+02:00`).

```python
spark.conf.set("spark.sql.session.timeZone", "UTC")   # un texte sans fuseau est lu comme de l'UTC
.withColumn("debut_utc",   F.to_timestamp("debut"))   # lit les deux formats
.withColumn("debut_paris", F.from_utc_timestamp("debut_utc", "Europe/Paris"))
.withColumn("jour",        F.to_date("debut_paris"))
```

`to_timestamp` respecte le décalage quand il est écrit, et applique le fuseau de la
session quand il est absent : les deux formats convergent.

**Impact mesuré : 1 816 sessions de 2024 changent de jour.** Toutes celles commencées
entre minuit et 1 h (2 h en été). Sur un rapport par jour, par heure ou par jour férié,
l'erreur aurait été invisible et fausse.

**Pourquoi stocker en UTC et calculer l'heure locale à côté :** un instant n'a qu'une
valeur en UTC, mais il en a deux en heure française une nuit par an — au passage à
l'heure d'hiver, 02:30 existe deux fois.

### Nouvelle — abonnés : email et téléphone

Codes postaux amputés de leur zéro initial → `F.lpad("adresse_code_postal", 5, "0")`
Emails avec majuscules et espaces → `F.lower(F.trim("email"))`
Téléphones en 5 formats → chiffres seuls, puis normalisation de l'indicatif :

```python
chiffres = F.regexp_replace("telephone", r"\D", "")
telephone = (F.when(chiffres.startswith("0033"), F.concat(F.lit("0"), chiffres.substr(5, 9)))
              .when(chiffres.startswith("33"),   F.concat(F.lit("0"), chiffres.substr(3, 9)))
              .otherwise(chiffres))
```
**Preuve :** les 12 085 numéros font tous 10 chiffres.

### ⚠️ Le doublon qu'il ne faut PAS supprimer

512 comptes partagent un email avec un autre compte. Mais :

| Cas | Comptes |
|---|---|
| Même email **et** même téléphone | 85 paires (170 comptes) |
| Même email, téléphones différents | 427 |

**Supprimer sur l'email aurait fusionné 427 vrais clients.** Aucun abonné n'est
supprimé : une colonne `doublon_probable` les signale, la fusion attendra le 4.4.

C'est la meilleure illustration du projet de la règle « avant de supprimer un doublon,
demande-toi si c'est vraiment la même chose ».

### Les valeurs vides : ne jamais inventer

1 547 montants vides restent vides. Les remplacer par 0 reviendrait à annoncer à la
direction que 1 547 recharges étaient gratuites. Une valeur vide est une information,
pas une erreur à effacer.

---

## G. Les règles qualité et la quarantaine (module 4.3)

Les anomalies de la partie B ne sont plus des hypothèses : elles sont **comptées,
nommées et isolées**. Mesure du 15/12/2026 à 02h14 sur 385 517 sessions.

### Le rapport qualité — une ligne par règle, historisé à chaque exécution

| Règle | Gravité | Lignes | Seuil et sa justification |
|---|---|---|---|
| `montant_x10` | bloquant | **1 114** | Prix au kWh > 1,50 € (sur ≥ 2 kWh). Sur les sessions saines il ne dépasse jamais 0,90 € ; les factures ×10 commencent à 2,47 €. **Aucune session entre les deux** — le seuil ne dépend d'aucun réglage fin. |
| `borne_inconnue` | bloquant | **963** | `point_id` absent de `silver_points` (jointure à gauche → `point_connu` vide) |
| `energie_negative` | bloquant | **564** | Une borne ne reçoit pas d'énergie de la voiture. La règle porte sur `< 0`, **pas** sur `= 0` : les échecs de démarrage à 0 kWh sont normaux. |
| `fin_avant_debut` | bloquant | **384** | Incohérence temporelle pure |
| `energie_aberrante` | bloquant | **191** | > 500 kWh. La plus grosse batterie du marché fait ~200 kWh. |
| `montant_vide` | avertissement | **1 541** | La session a eu lieu, son énergie compte. Elle reste dans silver, signalée. |
| `badge_inconnu` | avertissement | **519** | `mode_paiement = 'BADGE'` sans correspondance dans les badges des abonnés |

### Bloquant ou avertissement : la distinction qui porte tout le chapitre

- **Bloquant** — la ligne fausserait les chiffres : elle sort de silver et part en quarantaine.
- **Avertissement** — la ligne est utilisable mais incomplète : elle reste, avec une colonne `avertissements` qui le dit.

Un montant vide est un avertissement. Un montant ×10 est bloquant. La différence n'est
pas technique, elle est métier.

### Quarantaine, jamais suppression

| | Lignes |
|---|---|
| Entrée (après 4.2) | 385 517 |
| `silver_sessions_quarantaine` | **3 205** |
| `silver_sessions` (valides) | **382 312** |

**3 205 + 382 312 = 385 517.** Aucune ligne perdue.

La somme des règles bloquantes vaut 3 216, soit **11 de plus** que la quarantaine :
11 sessions cumulent deux motifs (`montant_x10, fin_avant_debut` × 4,
`borne_inconnue, energie_negative` × 2, `borne_inconnue, fin_avant_debut` × 2, etc.).

Supprimer au lieu de mettre en quarantaine, c'est perdre la preuve. Le jour où la
direction demande pourquoi le chiffre d'affaires a baissé entre deux versions du
rapport, il faut pouvoir montrer les lignes écartées **une par une, avec leur motif**.

### Un livrable concret pour l'équipe patrimoine

Les 963 sessions sur bornes inconnues se concentrent sur des points précis :
`ST-0961-P05` (10 sessions), `ST-0985-P02`, `ST-0918-P02`, `ST-0990-P05`,
`ST-0913-P03` (7 chacun)… Toutes sur des stations `ST-09xx`, au-delà des 182 stations
du référentiel : ce sont vraisemblablement des **bornes partenaires jamais déclarées**.
La liste part à l'équipe patrimoine ; une fois les bornes déclarées, ces sessions
reviennent dans silver au chargement suivant.

### ⚠️ Les défauts ne sont pas répartis dans le temps

Ma quarantaine compte **3 205 lignes** là où le cours en compte 3 197 — alors que je
traite **20 676 sessions de moins** (janvier 2026 manquant). Les comptes par règle sont
quasi identiques à ceux du cours (`montant_x10` 1 109 contre 1 109 en motif simple).

**Conclusion : la totalité des anomalies vit dans les fichiers 2024-2025.** Le taux de
rejet n'est pas un pourcentage stable, c'est un événement daté. C'est précisément ce
que le rapport qualité historisé (`silver_qualite_rapport`, en mode `append`) sert à
détecter : si `borne_inconnue` passe de 963 à 5 000 au prochain chargement, quelqu'un
a changé quelque chose à la source — et on le sait avant la direction.
