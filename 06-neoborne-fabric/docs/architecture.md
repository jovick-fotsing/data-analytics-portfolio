# Architecture NeoBorne — decisions et justifications

> Fichier maintenu au fil des chapitres. Deviendra la section
> "Architecture" du README GitHub. C'est le "pourquoi" qu'un
> recruteur demande en entretien.

## Espace de travail

- `NeoBorne_DEV` — environnement de developpement, capacite Fabric Trial
- `NeoBorne_PROD` — prevu au chapitre 6.3, alimente par pipeline de deploiement
- 8 dossiers par etape de pipeline : 01_Ingestion a 08_Orchestration
- Flux de taches : modele Medallion

## Convention de nommage

| Prefixe | Type d'element |
|---|---|
| `LH_` | Lakehouse |
| `WH_` | Warehouse |
| `EH_` | Eventhouse |
| `NB_` | Notebook |
| `PL_` | Pipeline |

- Pas d'espace, pas d'accent
- Tables en minuscules, prefixees par couche : `bronze_sessions`, `silver_sessions`
- En gold, faits et dimensions distingues : `fait_sessions`, `dim_station`
- Une seule langue pour tous les noms

## Choix de stockage par couche

| Couche | Stockage | Pourquoi ce choix |
|---|---|---|
| Bronze | Lakehouse `LH_Bronze` | Accueillir des fichiers bruts de 9 formats differents, tels quels, sans transformation |
| Silver | Lakehouse `LH_Silver` | Nettoyage de ~390 000 sessions en PySpark : ecriture Spark, donc Lakehouse |
| Gold | Warehouse `WH_Gold` | Modele en etoile ecrit en T-SQL (INSERT/UPDATE/MERGE), interroge par les analystes |
| Temps reel | Eventhouse `EH_Telemetrie` | Un evenement par seconde et par borne, interrogation en quelques secondes, KQL |

**Regle de decision appliquee :** le stockage se choisit par *qui ecrit les donnees
et dans quel langage*. Spark/Python -> Lakehouse. T-SQL -> Warehouse.
Flux horodate continu -> Eventhouse.

**Variante assumee :** beaucoup d'entreprises font la couche gold en Lakehouse.
Le Warehouse a ete retenu ici pour la capacite d'ecriture T-SQL complete
(transactions multi-tables) et parce que les deux outils sont au programme
des certifications DP-600 et DP-700.

**Requetes croisees :** le Warehouse lit directement les tables du Lakehouse
du meme espace de travail en nommage trois parties (`LH_Silver.dbo.silver_stations`),
sans copie intermediaire. Utilise au chapitre 5.2 pour construire les dimensions.

## Architecture medaillon : role de chaque couche

**Formule a retenir : bronze = la preuve, silver = la verite, gold = la reponse.**

| Couche | Regle | Exemple NeoBorne |
|---|---|---|
| Bronze | Stocker tout exactement comme ca arrive, sans aucune modification. Les doublons, dates mal formatees et montants faux restent. | `sessions_2024.csv` copie tel quel avec ses 1 263 doublons et ses heures en UTC |
| Silver | Corriger, harmoniser, dedoublonner, verifier les regles metier. Tables proches des sources. Les lignes invalides partent en **quarantaine**, pas a la poubelle. | Dates harmonisees, doublons supprimes, session a -12 kWh en quarantaine avec son motif |
| Gold | Organiser pour l'usage : modele en etoile, indicateurs, tables ML. Ne reflete plus les sources mais les questions du metier. | Table de faits sessions + dimensions station, point de charge, abonne, date, tarif |

**Pourquoi 3 couches et pas 1 :**

1. **Rejouabilite** — decouvrir au module 4 que les heures 2024 sont en UTC se corrige en changeant la regle silver et en relancant. Le bronze n'a pas bouge, la source n'est pas re-sollicitee.
2. **Tracabilite** — un chiffre conteste se remonte du gold au silver puis a la ligne exacte recue en bronze.
3. **Bon niveau pour chaque usage** — le data scientist part du silver (detaille), l'analyste et Power BI du gold (simple).
4. **Une mission par couche** — un chiffre faux se diagnostique : probleme de chargement = bronze, regle de nettoyage = silver, calcul d'indicateur = gold.

**Nuance entreprise (a savoir en entretien) :** Microsoft recommande en production **une couche par espace de travail**, pour controler les acces couche par couche. Ici les 3 couches sont dans `NeoBorne_DEV` par simplicite de formation.

## Format de stockage : Delta

Toutes les tables Fabric sont en **Delta** par defaut. Une table Delta est un dossier, pas un fichier :

- des fichiers **Parquet** (colonnes, compresses) : lire `SUM(energie_kwh)` ne lit que cette colonne
- un journal **`_delta_log`** : un JSON numerote par modification (un *commit* = une version)

Ce que le journal permet : le **voyage dans le temps**.

```sql
SELECT COUNT(*) FROM silver_sessions VERSION AS OF 1;  -- avant suppression des doublons
DESCRIBE HISTORY silver_sessions;                      -- historique des modifications
```

`VACUUM` purge les anciens fichiers ; par defaut les 7 derniers jours sont proteges.
Delta est un **standard ouvert** : lisible par Databricks ou Spark, les donnees ne sont pas enfermees chez Microsoft.

## Organisation interne des Lakehouses

**`Files/` — un dossier par source, un sous-dossier par livraison**

```
LH_Bronze/Files/raw/
  sessions/date_chargement=2026-01-15/
  referentiel/  abonnes/  tarifs/  marche_energie/
  maintenance/  avis/  meteo/  telemetrie/
```

Le format `date_chargement=2026-01-15` n'est pas decoratif : **Spark lit ce nommage et en fait une colonne** (partitionnement). Le `=` est obligatoire.

**`Tables/` — prefixe par couche**

- `LH_Bronze` : `bronze_sessions`, `bronze_points`, `bronze_stations`, `bronze_abonnes`, `bronze_maintenance`
- `LH_Silver` : `silver_sessions`, `silver_points`, `silver_abonnes`, `silver_quarantaine`

**Colonnes techniques ajoutees en bronze au chargement :** date du chargement + nom du fichier d'origine. C'est ce qui permet de remonter a la source d'une ligne.

**Schemas :** case *Schemas de Lakehouse* laissee cochee, tout range dans `dbo`. D'ou le nommage `LH_Silver.dbo.silver_stations`.

## Ingestion : les trois zones

| Endroit | Rôle | Qui écrit |
|---|---|---|
| `Files/landing/<source>/` | **Zone d'atterrissage** — la boîte aux lettres où le système externe dépose | Le système source |
| `Files/raw/<source>/date_chargement=AAAA-MM-JJ/` | **Archives** — chaque livraison conservée et datée | Le pipeline |
| `Tables/dbo/bronze_<source>` | **Table bronze** — lisible en SQL et en Spark | Le pipeline |

Séparer l'atterrissage des archives permet de **rejouer** une livraison passée
sans redemander les fichiers à la source.

## Pipeline `PL_Ingestion` — principes retenus

**1. Idempotence.** L'écriture en table se fait en mode **Remplacer**, pas Ajouter.
Relancer le pipeline deux fois le même jour laisse la table identique. Avec un simple
ajout, chaque relance dupliquerait toutes les sessions. L'historique Delta conserve
la version précédente, donc rien n'est perdu.

> Choix assumé : relire 390 000 lignes reste rapide. Au-delà de quelques centaines
> de millions de lignes, on passerait au chargement incrémental (MERGE / Upsert),
> traité au chapitre 2.6.

**2. Archivage en format Binaire.** La copie `landing → raw` transporte les octets
sans interpréter le contenu : plus rapide, et aucun risque de mauvaise lecture.
La copie `raw → table` lit en `DelimitedText`.

**3. Pipeline rejouable par paramètre.** Un paramètre `p_date` facultatif et une
variable `v_date` calculée :

```
@if(empty(pipeline().parameters.p_date),
    formatDateTime(utcNow(), 'yyyy-MM-dd'),
    pipeline().parameters.p_date)
```

Sans paramètre, le pipeline charge à la date du jour. Avec `p_date = 2026-10-01`,
il rejoue la livraison de cette date. C'est ce qui rend un incident réparable
sans intervention manuelle.

**4. Enchaînement conditionnel.** Les activités sont reliées par le lien vert
*En cas de réussite* : si l'archivage échoue, la table n'est pas réécrite avec
des données incomplètes.

**5. Écart assumé avec le cours.** La découverte de partitions Fabric a été
abandonnée (voir registre des anomalies, partie D) : la colonne `date_chargement`
est alimentée directement par la variable de pipeline. Même résultat, et une
seule source de vérité pour la date au lieu d'écrire une date dans un nom de
dossier puis de la relire par analyse de chaîne.

## ⚠️ Noms de tables bronze attendus par la suite du projet

Extrait des notebooks et scripts de correction. **Tout écart casse les modules 4, 5 et 6**,
le plus souvent sans erreur explicite. À vérifier avant d'avancer.

| Table bronze | Source | Vue dans |
|---|---|---|
| `bronze_sessions` | sessions_2024/2025.csv | 17 références |
| `bronze_maintenance` | interventions_maintenance.xml | 13 |
| `bronze_meteo_secours` | meteo_villes_secours.csv | 10 |
| `bronze_avis` | avis_application.jsonl | 7 |
| `bronze_abonnes` | API abonnés (13 pages JSON) | 6 |
| `bronze_stations` | stations.geojson | 4 |
| `bronze_points` | points_de_charge.csv | 4 |
| `bronze_grille_tarifaire` | tarifs_offres.xlsx | 4 |
| `bronze_telemetrie` | flux temps réel | 3 |
| `bronze_prix_spot` | prix_spot_electricite.parquet | 2 |
| `bronze_meteo_api` | API Open-Meteo | 2 |
| `bronze_offres` | tarifs_offres.xlsx | 1 |

**Pièges déjà rencontrés :**
- `bronze_prix_spot` — surtout pas `bronze_marche_energie` (nom du dossier, pas de la table).
  Référencée par `Module5/5.2/02_procedure_charger_gold.sql` et `Module2/2.6/NB_Controle.ipynb`.
- `bronze_meteo_secours` — surtout pas `bronze_meteo`.

## Garde-fous du pipeline : détecter les chargements vides

**Origine.** Le 22/11, `Archiver_marche_energie` est passée au vert en copiant zéro
fichier : son filtre cherchait `*.csv`, le fichier était un `.parquet`. Statut succès,
dossier de destination vide. Un échec silencieux.

**Principe.** Le statut d'une activité ne dit pas si elle a fait quelque chose.
L'activité de copie, elle, sait combien elle a transféré : on lit sa sortie.

### Deux compteurs selon le format

La documentation Microsoft est explicite : *« `rowsCopied` ne s'applique pas lorsque
les fichiers sont copiés tels quels sans analyse »*, c'est-à-dire en format binaire.

| Activité | Format | Propriété à tester |
|---|---|---|
| `Archiver_*` | Binaire | **`filesWritten`** |
| `Charger_*` | DelimitedText / Parquet | **`rowsCopied`** |

Un contrôle sur `rowsCopied` n'aurait **pas** détecté le bug d'origine : la propriété
n'existe pas sur une copie binaire.

### Motif retenu : Si Condition → branche Vraie → Échec

Motif documenté par Microsoft pour faire échouer un pipeline sur une condition métier.

**Après chaque archivage :**

```
@equals(activity('Archiver_sessions').output.filesWritten, 0)
```
→ branche Vraie : activité **Échec**
- message : `@concat('Archivage vide : aucun fichier copie depuis landing/sessions le ', variables('v.date'))`
- code : `ARCHIVAGE_VIDE`

**Après chaque chargement en table :**

```
@less(activity('Charger_bronze_sessions').output.rowsCopied, 1)
```
→ branche Vraie : activité **Échec**
- message : `@concat('Chargement vide : 0 ligne ecrite dans bronze_sessions le ', variables('v.date'))`
- code : `CHARGEMENT_VIDE`

Branche Faux laissée vide : si la condition est fausse, l'activité Si Condition réussit
et la chaîne continue par sa flèche verte.

**Chaîne résultante par branche :**

```
Definir_date → Archiver_X → Verif_archivage_X → Charger_X → Verif_chargement_X
```

Le chargement ne part pas si l'archivage n'a rien produit.

⚠️ Nom de variable réel du projet : **`v.date`** (avec un point), et non `v_date`
comme écrit dans le cours.

### Pourquoi lire la sortie de la copie plutôt qu'un Lookup SQL

Un `SELECT COUNT(*)` via une activité Recherche fonctionne, mais coûte une requête
supplémentaire et teste la table après coup. L'activité de copie **sait déjà** combien
de lignes elle a écrites : lire sa sortie ne coûte rien et détecte le problème à la
source. Le Lookup reste utile pour ce que la copie ne peut pas faire — unicité d'une
clé, cohérence entre deux tables.

### Évolution prévue au module 2.6 : seuil relatif

Tester « zéro » n'attrape pas un chargement **partiel** : 50 000 lignes au lieu de
388 600 passerait au vert. La table de contrôle `ctl_chargements` du chapitre 2.6
stocke le bilan de chaque chargement — le garde-fou deviendra alors :

> échouer si le nombre de lignes est inférieur à 80 % de la dernière exécution réussie

### À faire : tester le garde-fou

Vider volontairement `landing/sessions` et relancer. **Un garde-fou jamais déclenché
n'est pas un garde-fou vérifié.**

### Origine externe

Motif consolidé après un échange LinkedIn avec un Tech Lead Data Cloud, qui a confirmé
la fréquence du problème et indiqué contrôler lui aussi le nombre de lignes. Sa seconde
remarque — récupérer le `lastModifiedDatetime` — pointe vers le filtre *Filtrer par
heure de dernière modification* de la source, donc vers le chargement incrémental
du chapitre 2.6.

## Ingestion d'un Excel « rangé pour les humains » — `DF_Tarifs`

`tarifs_offres.xlsx` a été préparé par la direction commerciale pour être lu à l'écran :
titres et notes au-dessus des tableaux, **nombre de lignes de titre différent selon
l'onglet**. Un Dataflow Gen2 (Power Query) est l'outil adapté : mise en forme à la
souris, pas de code, destination directe en table Lakehouse.

**Organisation des requêtes.** Une requête de base `Classeur_tarifs` ouvre le fichier
et liste les onglets ; elle n'a **aucune destination**. Quatre requêtes la *référencent*
(une par onglet). Si le fichier change d'emplacement, un seul point à corriger.

### Technique retenue : extraction robuste de l'en-tête

La méthode courante — *Supprimer les N premières lignes* — est fragile : une note
ajoutée au-dessus du tableau décale tout sans prévenir. À la place, on saute les lignes
**jusqu'à trouver l'en-tête attendu** :

```m
let
    Source = Classeur_tarifs,
    Onglet = Source{[Item = "Grille tarifaire", Kind = "Sheet"]}[Data],
    JusquAuxEnTetes = Table.Skip(Onglet, each [Column1] <> "code_offre"),
    EnTetes = Table.PromoteHeaders(JusquAuxEnTetes, [PromoteAllScalars = true])
in
    EnTetes
```

`Table.Skip(Onglet, each [Column1] <> "code_offre")` se lit : *saute tant que la
première colonne ne vaut pas `code_offre`*. Le nombre de lignes de titre n'a plus
d'importance.

En-tête attendu par onglet : `code_offre` (Offres, Grille tarifaire),
`periode` (Heures creuses), `type_site` (Objectifs 2026).

### Règle de typage en bronze : tout en texte

Power Query ajoute souvent une étape *Type modifié* automatique. **Elle est supprimée**,
et toutes les colonnes sont forcées en **Texte** avant écriture.

Raison : une conversion ratée ne laisse pas la valeur d'origine, elle produit une erreur,
et l'erreur n'arrive jamais dans la table — la donnée disparaît. Voir anomalie A6.

Vérification systématique : **Affichage > Qualité de colonne**, exiger **0 % d'erreur**
sur chaque colonne avant de publier.

### Traçabilité

Deux colonnes personnalisées ajoutées à chaque requête, en Texte :

| Colonne | Formule M |
|---|---|
| `_date_chargement` | `Date.ToText(Date.From(DateTimeZone.UtcNow()), "yyyy-MM-dd")` |
| `_fichier_source` | `"raw/tarifs/tarifs_offres.xlsx"` |

### Destinations

Une par requête, vers `LH_Bronze`, méthode **Remplacer**, paramètres automatiques
laissés actifs (la table est recréée à chaque actualisation en suivant les colonnes
de la requête — adapté au bronze, à éviter en gold où des mesures Power BI dépendront
d'un schéma stable).

Tables produites : `bronze_offres`, `bronze_grille_tarifaire`, `bronze_heures_creuses`,
`bronze_objectifs`.

Pas de planification : au module 6, c'est le pipeline maître qui déclenchera ce Dataflow.

## Ingestion par notebook — chapitre 2.4

Trois sources ne passent ni par un pipeline de copie ni par un Dataflow : formats
imbriqués (JSON paginé, GeoJSON, XML) ou appel d'API. Code Python dans un notebook
PySpark attaché à `LH_Bronze` **épinglé comme Lakehouse par défaut**.

### Deux chemins d'accès aux fichiers, à ne pas confondre

| Avec quoi | Chemin |
|---|---|
| Python classique (`open`, `os`, `glob`, pandas) | `/lakehouse/default/Files/...` |
| Spark | `Files/...` (relatif) |

Ici : lecture en Python classique (fichiers petits, code plus lisible), écriture en
Spark via `saveAsTable()`.

### Deux fonctions communes aux trois notebooks

**`aplatir(objet)`** — met un JSON imbriqué à plat, tout en texte.
`{"adresse": {"ville": "Lyon"}}` → `adresse_ville = "Lyon"`. Les **listes restent en
texte JSON** (`badges` → `["BDG-000176-1"]`) ; elles seront dépliées en silver, une
ligne par badge, pour relier une session à son abonné.

**`ecrire_bronze(lignes, table)`** — écrit une table Delta avec un **schéma explicite
tout en texte**. Sans ce schéma forcé, Spark devine les types et **échoue sur une
colonne entièrement vide**. Mode `overwrite` + `overwriteSchema`.

### Idempotence, encore

L'API renvoie à chaque appel la liste complète des abonnés : c'est une **photo du jour**.
La table est donc remplacée, et les photos précédentes restent archivées dans
`Files/raw/abonnes/date_chargement=.../`. Relancer le notebook donne le même résultat.

### Points de robustesse repérés dans le code

- `livraisons()` affiche `source : N fichier(s) trouvé(s)` — garde-fou intégré contre
  le glob qui ne trouve rien et la table vide silencieuse.
- `(station.get("geometry") or {})` — gère les 3 stations sans géométrie sans planter.
- `time.sleep(0.2)` entre deux pages, `time.sleep(1)` entre deux villes — on ne
  bombarde pas un serveur public.
- `reponse.raise_for_status()` — arrête net sur un code HTTP d'erreur plutôt que de
  traiter une réponse vide.

### Volumes attendus

| Table | Lignes | Colonnes |
|---|---|---|
| `bronze_abonnes` | 12 085 | 22 |
| `bronze_meteo_api` | 22 860 (30 villes × 762 jours) | 11 |
| `bronze_stations` | 180 | — |
| `bronze_maintenance` | ~6 700 | — |
| `bronze_avis` | 4 600 | — |

### Conditions d'utilisation d'Open-Meteo

Gratuite pour un usage non commercial — le cas d'un projet de formation. Un usage en
production relèverait d'une offre commerciale. **À mentionner dans le README** : citer
ses sources et leurs conditions est un réflexe professionnel.

## A verifier / a completer

- (rien pour l'instant)
