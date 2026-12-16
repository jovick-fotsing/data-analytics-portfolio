# Journal de bord — Projet NeoBorne (formation Microsoft Fabric)

> Deux lignes par chapitre suffisent. Ce fichier sert a trois choses :
> le README GitHub, le post LinkedIn, et les reponses en entretien.
> Ce qui n'est pas note ici est perdu : la capacite Fabric expire.

**Demarrage de l'essai Fabric :** 18 / 10 / 2026
**Expiration (60 jours) :** 17 / 12 / 2026  <-- DEADLINE DURE, non prolongeable

---

## Module 1 — Decouverte

- Chiffres :
- Blocage rencontre / solution :
- Ecrit par moi :
- Capture prise :

## Module 2 — Ingestion (bronze)

### Chiffres

- `bronze_points` : 1 045 lignes, 1 045 `point_id` distincts (aucun doublon)
- `bronze_meteo_secours` : 22 860 lignes, 30 villes
- `bronze_sessions` : 388 600 lignes, 385 517 `session_id` distincts
- 9 formats sources différents dans le kit
- Pipeline `PL_Ingestion` : 3 activités puis 5, ~30 s par copie

### Blocages rencontrés et résolution

**1. Chemin avec `=` refusé par le chargement sans code (2.1)**
« Charger dans des tables » renvoie HTTP 400 `BadRequest` sur un chemin contenant `=`,
alors que `date_chargement=AAAA-MM-JJ` est la convention de partitionnement Hive attendue
par Spark et par les notebooks des chapitres 2.4 et 2.6. Incohérence entre deux outils
du même produit.
→ Chargement depuis un chemin simple, puis rangement du fichier dans le dossier partitionné.
→ Piège évité : renommer le dossier sans `=` fait échouer le glob du notebook 2.4,
   qui écrit alors une table **vide sans lever d'erreur**.

**2. `PartitionDiscoveryWithInvalidPartitionRootPath` (2.2) — non résolu, contourné**
L'activité de copie refuse la découverte de partitions sur `raw/sessions`, avec une
configuration pourtant identique au cours. Testé : `raw/sessions`, `Files/raw/sessions`,
suppression d'un dossier parasite. Sans effet.
→ Découverte de partitions désactivée ; `date_chargement` alimentée par une colonne
   supplémentaire valant `@variables('v.date')`.
→ Même résultat, et une seule source de vérité pour la date au lieu d'écrire une date
   dans un nom de dossier puis de la relire par analyse de chaîne.

**3. Colonnes supplémentaires non écrites (2.2) — non résolu, contourné**
`_fichier_source` et `date_chargement` absentes de `bronze_sessions` (10 colonnes au lieu
de 12) malgré une configuration conforme : lignes cochées, mappage vide.
→ Sans impact aval : `lire_bronze()` au module 4 ajoute ces colonnes si absentes,
   et `NB_Merge_Bronze` au 2.6 les recrée avec `.withColumn()`.
→ Arbitrage temps/valeur assumé : contourné plutôt que creusé.

**4. Activité de copie « réussie » qui ne copie rien (2.2)**
`Archiver_marche_energie` au vert, `raw/marche_energie` vide. Son filtre source cherchait
`*.csv` alors que le fichier est `prix_spot_electricite.parquet` : zéro correspondance,
zéro fichier, statut succès.
→ **Leçon : « réussi » ne veut pas dire « a fait quelque chose ».** Toujours vérifier le
   nombre de lignes lues/écrites dans les détails de l'activité, pas seulement le statut.

**5. Chemin dédoublé `raw/raw/marche_energie` (2.2)**
Le champ **Conteneur** (`raw`) et le champ **Chemins génériques** (`raw/marche_energie`)
se concatènent. Le chemin générique est relatif au conteneur, pas à `Files`.
→ Chemin générique réduit à `marche_energie`.

**6. Nom de table divergent du reste du projet (2.2)**
Table nommée `bronze_marche_energie` d'après le nom du dossier. Les scripts du module 5
(`02_procedure_charger_gold.sql`) et du 2.6 attendent `bronze_prix_spot`.
→ Corrigé avant d'avancer. Liste des 12 noms de tables bronze attendus consignée
   dans `architecture.md` et vérifiée à chaque création.

### Méthode de débogage retenue

**Lire le chemin cité dans le message d'erreur, caractère par caractère, avant de relire
la configuration.** Les deux erreurs de chemin de la journée étaient entièrement lisibles
dans le texte de l'erreur : l'une listait les caractères autorisés, l'autre affichait
`raw/raw`. Plus rapide que de parcourir les onglets champ par champ.

**Vérifier la réalité avant le reflet.** Une colonne manquante en SQL peut venir du
point de terminaison SQL, synchronisé de façon asynchrone. La vue Lakehouse lit le Delta
directement : c'est elle qui dit la vérité.

### Quarantaine — les trois tables qualité (4.3, 15/12/2026, 02h16)

| Table | Lignes | Rôle |
|---|---|---|
| `silver_sessions` | **382 312** | Lignes valides, colonne `avertissements` conservée |
| `silver_sessions_quarantaine` | **3 205** | Lignes rejetées + motif + date du contrôle |
| `silver_qualite_rapport` | **7** | Une ligne par règle et par exécution, en mode `append` → historique |

`3 205 + 382 312 = 385 517` : aucune ligne perdue. Le détail des 7 règles, leurs seuils
et leur justification sont en **partie G** de `anomalies.md`.

**Le résultat le plus intéressant du module.** Ma quarantaine compte 3 205 lignes quand
celle du cours en compte 3 197 — avec 20 676 sessions de moins à traiter. Les défauts
ne sont donc pas répartis uniformément : ils sont **tous** dans les fichiers 2024-2025.
Un taux de rejet n'est pas une constante, c'est un événement daté — et c'est exactement
ce que le rapport historisé sert à surveiller.

### 🎯 Le chiffre du projet — la chaîne complète bronze → silver

| Étape | Sessions | Énergie (MWh) | Chiffre d'affaires |
|---|---|---|---|
| Bronze typé (4.1) | 388 600 | 12 025,3 | 6 239 886 € |
| Dédoublonné (4.2) | 385 517 | 11 925,5 | 6 190 460 € |
| **Après quarantaine (4.3)** | **382 312** | **11 587,8** | **5 981 756 €** |
| **Écart total** | **− 6 288** | **− 437,5** | **− 258 130 € (−4,14 %)** |

> **258 130 € de chiffre d'affaires qui n'existaient pas.**
> Un tableau de bord branché directement sur la couche bronze les aurait annoncés
> à la direction. C'est la valeur produite par la couche silver, en un seul nombre.

Décomposition de l'écart :

| Cause | Montant | Part |
|---|---|---|
| Lignes chargées deux fois (4.2) | 49 426 € | 19 % |
| Erreurs de facturation ×10, bornes inconnues, énergies négatives, incohérences temporelles (4.3) | 208 704 € | 81 % |

L'écart relatif (−4,14 %) est légèrement supérieur à celui du cours (−3,9 %),
pour la raison déjà identifiée : les défauts sont concentrés dans 2024-2025,
et je traite moins de lignes saines que le cours.

### Captures prises

### Captures prises

| Fichier | Contenu |
|---|---|
| `06_rapport_qualite_7_regles.png` | Le rapport qualité : 7 règles, gravité, volumes — **la meilleure image du projet** |
| `07_quarantaine_motifs_cumules.png` | Répartition des motifs de rejet, dont les 11 sessions à double motif |
| `08_bornes_inconnues_top10.png` | Les bornes `ST-09xx` fantômes — le livrable pour l'équipe patrimoine |
| `09_lh_silver_6_tables.png` | `LH_Silver` : les 6 tables de la couche silver |
| `10_bilan_silver_sessions.png` | Le bilan final : 382 312 / 11 587,8 MWh / 5 981 756 € |
| `11_ecriture_trois_tables.png` | L'écriture des 3 tables qualité (valides, quarantaine, rapport) |
| `12_scd2_trois_periodes.png` | SCD 2 : AB-000023 et ses 3 périodes d'offre |
| `13_grille_tarifaire_36_lignes.png` | La grille historisée : 4 offres x 3 classes x 3 périodes |
| `14_fusion_12085_comptes_12000_clients.png` | 12 085 comptes, 12 000 clients |
| `15_degat_update_sans_where.png` | L'`UPDATE` sans `WHERE` : 12 085 lignes écrasées |
| `16_restore_historique_6_versions.png` | Le `RESTORE` et les 6 versions Delta |
| `17_ia_prompt_paresseux_degats.png` | Le code de l'IA : 6 729 -> 5 486 lignes, 1,79 M EUR au lieu de 2,20 M |
| `18_ia_cout_total_reel.png` | Le vrai total, pour comparaison : 2 203 628,19 EUR |
| `19_maintenance_controles_corrige.png` | Le corrigé : 6 729 lignes, 0 vide, 60 ouvertes, 2 203 628,19 EUR |
| `20_optimisation_bilan.png` | **Le bilan des 4 rangements** : fichiers, poids et temps côte à côte |
| `21_optimize_200_fichiers_vers_1.png` | `OPTIMIZE ZORDER VORDER` : 200 fichiers retirés, 1 ajouté |

### Écrit par moi

- Pipeline `PL_Ingestion` complet : variable `v_date`, paramètre `p_date`, 4 activités
  de copie en 2 branches parallèles
- Les 4 contrôles SQL après chaque chargement
- Les requêtes de détection d'anomalies (casse constructeurs, doublons sessions)

### Captures prises

- `01_workspace_taskflow.png` — les 8 dossiers et le flux de tâches Medallion
- `02_anomalie_casse_constructeurs.png` — le `GROUP BY` révélant 8 constructeurs pour 4
- à prendre : le canevas de `PL_Ingestion` avec ses 2 branches au vert

### Chapitre 2.4 — ingestion par notebook (API et formats imbriqués)

**Tables produites**

| Table | Lignes | Colonnes |
|---|---|---|
| `bronze_abonnes` | 12 085 | 22 |
| `bronze_stations` | **182** (le kit en annonce 180) | 16 |
| `bronze_maintenance` | 6 729 | 16 |
| `bronze_avis` | 4 600 | 9 |

**Blocages rencontrés et résolution**

**7. Indentation perdue au copier-coller (deux fois)**
`IndentationError: expected an indented block`. Copier du Python depuis une page web
fait sauter les espaces de début de ligne. En Python l'indentation est de la **syntaxe**,
pas de la mise en forme.
→ Code recopié depuis les fichiers `.ipynb` en local plutôt que depuis la page.
→ Toutes les cellules du chapitre consolidées dans `notes/code-module-2-4.md`.

**8. `HTTPError 503` sur l'API des abonnés**
`BASE_URL` pointait sur `github.com/<compte>/<depot>/blob/main/...` — l'adresse de la
**page web**. GitHub renvoyait du HTML puis refusait la requête.
→ `raw.githubusercontent.com/<compte>/<depot>/main/...`, sans `/blob/`.
→ **Règle retenue : `raw.` sert aux machines, `github.com` sert aux humains.**

**9. `ReadTimeout` sur Open-Meteo**
L'API répondait en 2 ms lors d'un test direct : incident réseau ponctuel, pas une panne.
Le problème réel était que **le code n'y survivait pas** : 30 appels séquentiels, et un
seul timeout faisait perdre les villes déjà récupérées.
→ Fonction de reprise avec attente croissante (2 s, 4 s, 8 s), timeout porté à 120 s,
   et distinction entre erreur **transitoire** (429, 5xx, timeout → on réessaie) et
   erreur **définitive** (404 → on arrête tout de suite).

**10. `0 fichier(s) trouvé(s)` puis `IndexError` — trois fois**
Le glob `raw/<source>/date_chargement=*/<fichier>` ne trouvait rien : dossier resté
nommé `2026_11_21` (contournement du chapitre 2.1 jamais annulé), et fichiers sources
jamais déposés.
→ **Le garde-fou a fonctionné** : le `print` de `livraisons()` a donné le diagnostic
   immédiat là où `IndexError: list index out of range` n'apprenait rien.
→ **Solution définitive au problème du chapitre 2.1** : l'interdiction du `=` venait de
   l'interface, pas du stockage. Depuis un notebook, Python crée et manipule ces dossiers
   librement. D'où la fonction `installer()` : *on dépose où l'interface accepte, on range
   en Python où Spark attend.*

**11. Fichier chargé à la racine de `Files/`**
Le panneau « Charger des fichiers » a un champ de dossier de destination, vide par défaut.
Laissé vide, le fichier atterrit à la racine.
→ Saisir le chemin relatif (`raw/maintenance/date_chargement=AAAA-MM-JJ`) avant de charger.

### Ce que j'ai écrit moi-même au 2.4

- La fonction de reprise sur incident réseau pour les appels API
- La fonction `installer()` de rangement des livraisons
- Les cellules de diagnostic (`glob` sur les dossiers, vérification des trois sources)

### À vérifier

- `bronze_stations` : **182 lignes contre 180 annoncées**. Doublons, ou documentation
  approximative ? `COUNT(*)` vs `COUNT(DISTINCT station_id)` tranchera.
- Les 3 stations sans géométrie annoncées par le cours.
- Les anomalies de l'étape 5 : codes postaux à 4 chiffres, emails avec majuscules ou
  espaces, abonnés sans véhicule, deux conventions de date et de coût en maintenance.

## Module 3 — Temps reel (Eventstream)

- Chiffres :
- Blocage rencontre / solution :
- Ecrit par moi :
- Capture prise :

## Module 4 — Nettoyage (silver)

### Point de départ — `silver_sessions` typée mais non nettoyée (4.1, 15/12/2026)

| Mesure | Valeur |
|---|---|
| Lignes | **388 600** |
| Énergie totale | **12 025,27 MWh** |
| Chiffre d'affaires brut | **6 239 885,59 €** |

**Ces trois totaux sont faux, et c'est le point de l'exercice.** Ils comptent
les 3 083 doublons, les montants multipliés par 10 et les 568 énergies négatives.
À comparer aux totaux propres à la fin du 4.3 : l'écart est la valeur produite
par la couche silver.

Écart avec le cours (409 276 lignes, 12 646 MWh, 6,56 M€) : la livraison de
janvier 2026 du chapitre 2.6 n'a pas été chargée, soit 20 676 sessions de moins
(−5,05 %). Les trois mesures sont inférieures dans la même proportion, ce qui
confirme qu'il n'y a pas d'autre écart.

### Défauts constatés à l'entrée du silver

| Défaut | Volume |
|---|---|
| Lignes en double sur `session_id` | 3 083 |
| Montants vides | ~1 555 |
| Énergies négatives | ~569 |
| `point_id` distincts | 1 446, pour 1 045 bornes au référentiel → clés orphelines |
| Session datée de 2023 | 1 — fuseau UTC du 31/12/2023 23:12 pour une recharge du 1er janvier |

### Après nettoyage — les trois tables silver (4.2, 15/12/2026, 02h02)

| Table | Lignes | Contrôle |
|---|---|---|
| `silver_points` | **1 045** | 4 constructeurs (Voltaris 364, Nordwatt 245, EkoCharge 242, Amperio 194) ; 0 date vide ; 29 086 282,63 € de parc |
| `silver_abonnes` | **12 085** | 170 doublons signalés (85 paires), 0 téléphone anormal, 0 code postal anormal, **aucun abonné supprimé** |
| `silver_sessions` | **385 517** | 2024 = 157 908, 2025 = 227 609 ; 0 date illisible ; plus aucune ligne datée 2023 |

### Avant / après — ce que la couche silver a corrigé

| Mesure | Bronze typé (4.1) | Silver nettoyé (4.2) | Écart |
|---|---|---|---|
| Sessions | 388 600 | **385 517** | − 3 083 (−0,79 %) |
| Énergie | 12 025,3 MWh | **11 925,5 MWh** | − 99,8 MWh (−0,83 %) |
| Chiffre d'affaires | 6 239 886 € | **6 190 460 €** | − 49 426 € (−0,79 %) |

**C'est le chiffre du projet.** 49 426 € de chiffre d'affaires qui n'existaient pas,
reportés pendant deux ans par 3 083 lignes chargées deux fois. Un tableau de bord
bâti directement sur le bronze aurait affiché ces 49 426 € à la direction.

À noter : l'énergie baisse un peu plus vite que le nombre de lignes (−0,83 % contre
−0,79 %). Les sessions dupliquées étaient donc légèrement plus énergivores que la
moyenne — ce ne sont pas des doublons tirés au hasard.

### Blocages rencontrés / solution

**103 dates d'installation perdues silencieusement** (anomalie A8). Le contrôle du
notebook annonçait 0 dates vides, j'en avais 103 (9,9 % du parc). Diagnostic en une
cellule : afficher les valeurs brutes des lignes devenues nulles. Résultat :
`01/02/2023 00:00` — un **quatrième format** de date, avec l'heure collée derrière.
Le regex du cours exigeait `$` juste après l'année, donc toute date suivie d'une heure
tombait à `null` **sans erreur**. Correction : retirer les `$` et découper les 10
premiers caractères avant conversion. 103 → 0.

*Leçon — la même que mon post LinkedIn :* un `CASE WHEN` sans branche `otherwise`
ne plante jamais. Il efface. Sans le contrôle `dates_vides`, l'ancienneté du parc
aurait été calculée sur 942 bornes au lieu de 1 045.

**`silver_points` absente de l'explorateur.** La cellule d'écriture n'avait pas été
exécutée. Les contrôles affichaient les bons chiffres — mais sur un DataFrame en
mémoire, jamais écrit sur disque. Encore une fois : un résultat vert à l'écran ne
prouve pas qu'un objet existe.


### Écrit par moi

À partir du module 4, les notebooks sont **importés depuis les corrections du
formateur** plutôt qu'écrits — arbitrage assumé vu le délai d'expiration de l'essai.
Ce qui reste écrit par moi : le pipeline `PL_Ingestion`, le Dataflow `DF_Tarifs`,
les garde-fous, la fonction de reprise sur incident réseau, `installer()`, et
les requêtes de détection des 7 anomalies.

### Captures prises

### Historisation SCD 2 et fusion des clients (4.4, 15/12/2026, 16h)

| Table | Lignes | Role |
|---|---|---|
| `silver_abonnes_offres` | **13 828** (dont 11 165 courantes) | Historique des offres par abonne, en SCD type 2 |
| `silver_grille_tarifaire` | **36** (dont 12 courantes) | 4 offres x 3 classes de puissance x 3 periodes tarifaires |
| `silver_abonnes` | 12 085 comptes / **12 000 clients** | Colonnes `id_client` et `compte_principal` ajoutees |

**Chiffres identiques au cours a l'unite pres.** Contrairement aux 4.2 et 4.3, rien ici
ne depend des sessions : l'ecart de janvier 2026 ne joue pas.

**La question a laquelle le type 2 repond.** L'abonne `AB-000027` est en offre PLUS
aujourd'hui, mais il etait en ESSENTIEL jusqu'au 2 mai 2025. Recalculer une session de
mars 2025 avec son offre actuelle donnerait 23,94 EUR au lieu de 28,66 EUR — on
declarerait fausse une facture juste. C'est exactement le calcul du 5.2 sur les
sessions x10.

**12 085 comptes, 12 000 clients.** Les 85 comptes secondaires recoivent l'`id_client`
du compte principal, mais **aucun n'est supprime** : leurs sessions restent rattachees
a quelque chose. Le jour ou la direction demande combien il y a de clients, la bonne
reponse est 12 000.

**Verification manuelle d'une facture, au centime.** Session `SES-2501-0157910`,
1er janvier 2025 a 00h42 (heure de Paris, donc heures creuses), borne `ST-0119-P04`
(DC 300 kW = classe DC_HPC), abonne `AB-004411` en ESSENTIEL. La grille en vigueur ce
jour-la est celle de septembre 2024 : **0,59 EUR le kWh en heures creuses**.
`17,988 x 0,59 + 0,50 EUR de frais de session = 11,11 EUR` — exactement le montant
facture. Le modele est juste avant meme d'avoir ecrit la couche gold.

### Reparer une erreur de production avec le voyage dans le temps (4.4 partie D)

Exercice volontairement destructeur : un `UPDATE` sans `WHERE` sur `silver_abonnes`.

| Etape | Resultat |
|---|---|
| `UPDATE ... SET offre_actuelle = 'PLUS'` | **12 085 lignes modifiees** — une seule offre dans toute la table |
| `RESTORE TABLE ... TO VERSION AS OF 3` | 4 fichiers retires, 4 restaures, 10 secondes |
| Apres restauration | ESSENTIEL 5 671, PLUS 4 553, PRO_FLOTTE 1 861 = **12 085** |
| `id_client` | **12 000 clients**, intact |

**Pourquoi la version 3.** `DESCRIBE HISTORY` listait : 0 CREATE, 1 ADD COLUMNS,
2 UPDATE (remplissage par defaut), **3 MERGE** (la fusion des 85 doublons), puis
4 UPDATE (l'erreur). La version 3 est le dernier etat sain. On ne devine pas ce
numero : on lit l'historique avant de restaurer.

**`id_client` survit** parce qu'il a ete pose a la version 3, donc avant l'erreur.
Restaurer un etat anterieur ne fait pas perdre le travail anterieur a cet etat.

**Le `RESTORE` n'efface pas l'erreur.** L'historique compte maintenant **6 versions** :
la version 5 est le RESTORE lui-meme, la version 4 (l'erreur) reste visible. On peut
donc aussi annuler un RESTORE. Detail interessant : la ligne du RESTORE porte un
`userId` vide — c'est une operation systeme, pas une ecriture utilisateur.

**La limite a connaitre.** `VACUUM` supprime les fichiers des anciennes versions au-dela
de 7 jours par defaut. Delta n'est pas une sauvegarde : c'est un filet de securite a
court terme.

### Blocage rencontre / solution (4.4)

**`bronze_grille_tarifaire` introuvable.** Le Dataflow Gen2 `DF_Tarifs` avait nomme la
table `bronze_grille`. Voir la partie D-bis de `anomalies.md` : c'est le troisieme
incident de nommage du projet, tous produits par un outil visuel. Correction en une
cellule (copie Delta sous le nom canonique) plutot qu'en modifiant le notebook — qui
aurait fallu re-modifier au module 6.

### Code genere par IA : le controle qui ment (4.5, 15/12/2026, 16h20)

Exercice : donner a une IA un prompt paresseux (« Nettoie ma table bronze_maintenance en
PySpark »), executer son code, et compter.

| Mesure | Code de l'IA | Reel | Ecart |
|---|---|---|---|
| Lignes | **5 486** | 6 729 | **− 1 243 (18,5 %)** |
| Cout total | **1 794 220,24 EUR** | 2 203 628,19 EUR | **− 409 408 EUR (18,6 %)** |

Le code tourne **sans la moindre erreur**. Il est propre, commente en francais. Quatre
defauts, aucun n'etant une faute de PySpark — ce sont des defauts de connaissance des
donnees :

1. `to_timestamp()` sans format : lit `2024-01-01T08:27:00`, pas `01/01/2024 13:25`.
   Les 1 192 interventions d'ElecServices Sud tombent a vide.
2. `.cast("double")` sur le cout : `735,85 EUR` n'est pas un nombre pour Spark.
3. `.dropna(subset=["cloture"])`, commente « suppression des valeurs manquantes ».
4. Aucun fuseau : les dates sont en heure de Paris, traitees comme de l'UTC.

#### Le resultat que le cours n'annonce pas

Le cours annonce `6 729 -> 6 669` et `1 192 dates d'ouverture vides`. **J'ai mesure
`6 729 -> 5 486` et `0 date vide`.** Mon chiffre est le bon, et les deux annonces du
cours sont incompatibles entre elles.

La raison : `dropna(subset=["cloture"])` ne supprime pas que les 60 interventions
ouvertes. La cloture d'ElecServices Sud est au meme format francais que son ouverture,
donc elle tombe vide elle aussi — et ces 1 192 lignes partent avec. Reste 60 + 1 192
moins 9 interventions a la fois ElecServices et non cloturees = **1 243 lignes perdues**.

**Le controle « 0 date d'ouverture vide » est vert parce que les lignes qui auraient
montre le probleme ont deja ete supprimees.** C'est la lecon du chapitre, en plus fort
que ce que le cours prevoyait : un controle n'est fiable que lu *a cote* du comptage des
lignes. Vert sur une table amputee ne veut rien dire.

Coherence du chiffre : 409 408 EUR manquants = 392 950 EUR d'ElecServices Sud
+ 16 458 EUR d'interventions Interne non cloturees. Les deux causes s'additionnent
exactement.

#### Le corrige : tout rentre dans l'ordre

| Controle | Attendu | Obtenu |
|---|---|---|
| Lignes | 6 729 -> 6 729 | **6 729** |
| `ouverture_vide` / `cout_vide` | 0 / 0 | **0 / 0** |
| `non_cloturees` | 60 | **60** |
| `durees_negatives` | 0 | **0** |
| `cout_total` | 2 203 628,19 EUR | **2 203 628,19** |
| `silver_maintenance_pieces` | 2 105 | **2 105** |

#### Le piege le plus discret du chapitre

Pour nettoyer `1 065,88 EUR`, la correction naive retire le symbole et remplace la
virgule — mais laisse l'espace des milliers, et le cast renvoie vide. 17 couts perdus,
invisibles dans un apercu de 20 lignes. Ne pas retirer ce qui gene, garder uniquement
ce qui est legitime :

```python
F.regexp_replace(F.regexp_replace("cout", r"[^0-9,\.]", ""), ",", ".").cast("double")
```

### Optimisation de silver_sessions — mesure avant / apres (4.6, 15/12/2026, 16h40)

Quatre rangements des **memes** lignes, deux requetes chronometrees sur chacun.
Les trois resultats sont identiques partout : 382 312 sessions / 11 587,8 MWh,
15 459 sessions et 241 663,82 EUR en juin 2025, 301 sessions sur `ST-0118-P04`.
Les deux `assert` du notebook passent.

| Rangement | Fichiers | Poids | V-Order | Toute la table | Juin 2025 | Un point |
|---|---|---|---|---|---|---|
| Labo A : 400 petits fichiers | 400 | 27,7 Mo | non | 1,60 s | 1,79 s | 1,50 s |
| Labo A apres `OPTIMIZE VORDER` | **1** | 14,7 Mo | oui | 0,34 s | 0,39 s | 0,36 s |
| Labo B : partitionne par jour | 731 | 26,9 Mo | non | 1,36 s | 0,48 s | 1,27 s |
| `silver_sessions` AVANT | 200 | 23,9 Mo | non | 0,63 s | 0,83 s | 0,62 s |
| **`silver_sessions` APRES** | **1** | **14,5 Mo** | **oui** | **0,35 s** | **0,38 s** | **0,42 s** |

#### Le gain sur la vraie table

`OPTIMIZE ZORDER BY (point_id) VORDER` : **200 fichiers retires, 1 ajoute.**

| Mesure | Avant | Apres | Gain |
|---|---|---|---|
| Poids | 23,9 Mo | 14,5 Mo | **− 39 %** |
| Requete sur toute la table | 0,63 s | 0,35 s | **− 44 %** |
| Requete sur un mois | 0,83 s | 0,38 s | **− 54 %** |
| Requete sur une borne | 0,62 s | 0,42 s | **− 32 %** |

**Pas une ligne, pas un euro n'a bouge.** Seul le rangement des fichiers a change.
C'est la definition d'une optimisation : si un chiffre bouge, ce n'en est pas une.

#### Partitionner par jour : la fausse bonne idee, chiffree

Compare les lignes 3 et 5 du tableau. Les memes 382 312 sessions, partitionnees par
jour (731 dossiers) contre un seul fichier compacte :

| | Par jour | 1 fichier | Rapport |
|---|---|---|---|
| Poids | 26,9 Mo | 14,5 Mo | **x1,9** |
| Toute la table | 1,36 s | 0,35 s | **x3,9 plus lent** |
| Une borne | 1,27 s | 0,42 s | **x3,0 plus lent** |
| **Juin 2025** | 0,48 s | 0,38 s | **x1,3 plus lent** |

La derniere ligne est la plus parlante : **meme la requete sur un mois — celle que le
partitionnement par date est cense accelerer — reste plus lente qu'un seul fichier
compacte.** 731 fichiers de 37 Ko en moyenne : chacun repete ses metadonnees et
compresse moins bien, et le cout d'ouverture de 731 fichiers depasse le benefice de
n'en lire que 30.

La regle de Microsoft : viser au moins 1 Go par partition. Ici on est a 37 Ko.
Verdict NeoBorne : **on ne partitionne pas.** On compacte, et on active le V-Order.

#### Ce que je m'etais dit avant de lancer, et qui etait faux

Je pensais que `silver_sessions` etait deja compacte, parce qu'elle avait ete ecrite
une seule fois avec l'ecriture optimisee active. Elle faisait **200 fichiers**. Une
ecriture Spark produit par defaut autant de fichiers que de partitions en memoire
(200), et l'ecriture optimisee ne les regroupe pas toujours. D'ou la regle :
**mesurer, pas supposer.** `DESCRIBE DETAIL` repond en une seconde.

#### VACUUM

`VACUUM ... DRY RUN` ne liste quasiment rien : tous les fichiers de la table datent
de moins de 7 jours. `VACUUM ... RETAIN 168 HOURS` s'execute sans rien supprimer.
C'est le resultat attendu — et le voyage dans le temps du 4.4 reste intact.

Le bon rythme en production : une fois par semaine, `OPTIMIZE` puis `VACUUM` sur les
tables silver. A automatiser au module 6.

#### Pour que le V-Order survive aux reecritures

`ALTER TABLE ... SET TBLPROPERTIES ('delta.parquet.vorder.enabled' = 'true')` pose le
V-Order sur la table, mais une reecriture avec `overwriteSchema = true` peut remettre
les proprietes a zero. Ligne ajoutee en tete de `NB_Silver_Sessions` :

```python
spark.conf.set("spark.sql.parquet.vorder.default", "true")
```

### Export du 15/12/2026 (02h45)

9 notebooks, le dashboard temps reel et les requetes KQL sont sortis de Fabric vers
`mon_travail/`. Un seul probleme : **l'export de `NB_API_Meteo` est revenu vide**
(aucun `requests.get`, aucun timeout, aucune boucle). Reconstruit depuis la correction
du 2.4, enrichi de `appel_meteo()` (reprise 4 essais, delai qui double) et de la reprise
sur archive. L'en-tete du notebook porte la note de reconstruction.

*Lecon :* verifier le contenu d'un export, pas sa presence. Un fichier de 10 ko peut
etre une coquille vide — encore une fois, « reussi » ne veut pas dire « a fait quelque chose ».

Reste a sortir : `PL_Ingestion` et `DF_Tarifs` (pas d'export en un clic — captures,
ou integration Git de l'espace de travail).

## Module 5 — Modelisation (gold / warehouse)

### Le plan de la couche gold (5.1, 15/12/2026, 19h30)

Chapitre sans code : le livrable est **un plan**, ecrit dans `notes/modele-gold.md`
(7 fiches, matrice en bus, conventions) et dessine dans `notes/schema-gold.mmd`
+ `captures/22_schema_gold_constellation.png`.

**Deux faits, cinq dimensions, deux dimensions partagees** — une constellation :

| | dim_date | dim_point_de_charge | dim_abonne | dim_offre | dim_panne |
|---|---|---|---|---|---|
| `fait_sessions` (382 312) | X | X | X | X | |
| `fait_maintenance` (6 729) | X | X | | | X |

#### Les quatre verifications de grain

| Verification | Resultat |
|---|---|
| `COUNT(*)` vs `COUNT(DISTINCT session_id)` | **382 312 / 382 312** |
| `COUNT(*)` vs `COUNT(DISTINCT intervention_id)` | **6 729 / 6 729** |
| Sessions sans point de charge | **0** |
| Codes de panne | **7 + NULL** → 8 lignes `dim_panne` |

Le **0** de la troisieme ligne valide retrospectivement la decision du 4.3 : en mettant
les 963 sessions a borne inconnue en quarantaine, chaque ligne du fait trouve sa
dimension. Les membres speciaux qui serviront vraiment sont dans `dim_abonne` :
`-1` pour les paiements carte bancaire, `-2` pour les **519** badges non reconnus —
ceux-la sont des avertissements, donc ils entrent dans le fait et ont besoin d'une cle.

#### Blocage : deux dialectes SQL dans Fabric

`LEFT ANTI JOIN` renvoie `'ANTI' is not a recognized join option` dans le point de
terminaison SQL. C'est du **Spark SQL**, valable en cellule `%%sql` d'un notebook ;
le point de terminaison parle **T-SQL**. Version portable : `WHERE NOT EXISTS (...)`.

Le point de terminaison SQL n'est pas « du SQL Fabric » : c'est un moteur T-SQL pose
sur les memes fichiers Delta. Memes donnees, dialecte different — et le Warehouse du
5.2 est entierement en T-SQL.

#### La valeur ajoutee de la couche gold, en un exemple

La colonne `famille` de `dim_panne` n'existe dans aucune source : je la definis.
Sans elle, la direction lit 7 codes techniques. Avec elle :

| Famille | Correctives | Part |
|---|---|---|
| Materiel (E412, E720) | 824 | 27,2 % |
| Communication (E101) | 746 | 24,6 % |
| Electrique (E204, E550) | 718 | 23,7 % |
| Paiement (E310) | 517 | 17,1 % |
| Vandalisme (E601) | 227 | 7,5 % |

Et la ligne `PREV` evite que les **3 697 interventions preventives** — plus de la
moitie du fait — arrivent dans Power BI sous un « (Vide) » illisible.

#### Le piege du grain a retenir

`silver_maintenance_pieces` compte 2 105 lignes, une par piece. Les joindre a
`fait_maintenance` ferait apparaitre une intervention a 3 pieces **trois fois**, et
compterait son cout trois fois. Les pieces ont leur propre grain : ce serait un
**troisieme fait**, jamais des colonnes en plus. Un grain mal pose gonfle les chiffres
exactement comme les 3 083 doublons du 4.2 — sauf qu'il vient du modele, pas des donnees.


- Chiffres :
- Blocage rencontre / solution :
- Ecrit par moi :
- Capture prise :

### La couche gold en T-SQL (5.2, 15/12/2026, 20h)

`WH_Gold` cree, 7 tables, une procedure `charger_gold`, une vue `v_marge_sessions`.
Le Warehouse lit `LH_Silver` et `LH_Bronze` en **cross-database** : rien n'est copie,
le moteur T-SQL lit directement les fichiers Delta.

| Table | Lignes |
|---|---|
| `fait_sessions` | **382 312** |
| `fait_maintenance` | **6 729** |
| `dim_date` | 1 097 |
| `dim_point_de_charge` | 1 046 |
| `dim_abonne` | 13 829 |
| `dim_offre` | 5 |
| `dim_panne` | 9 |

Grain verifie : 382 312 / 382 312. Totaux identiques au silver. **Rejouable** :
`EXEC dbo.charger_gold;` relance deux fois donne exactement les memes chiffres.

#### Les sessions sans abonne

| Cle | Sessions | Signification |
|---|---|---|
| `-1` | **57 308** | Paiement carte bancaire : pas d'abonne, mais une offre (`SANS_ABONNEMENT`) |
| `-2` | **766** | Badge ou compte appli introuvable |
| — | **6 124** | `version_abonne_approchee = 1` : session hors des dates d'abonnement |

Les **6 124 sessions hors dates** sont une trouvaille metier, pas un bug : jusqu'a
30 jours avant l'inscription ou quelques jours apres la resiliation. Erreur de saisie
de date d'inscription, badge rendu en retard ? La session a eu lieu et elle a ete payee.
**Regle retenue : on ne jette rien, on rattache a la version la plus proche dans le
temps, et on le signale dans une colonne.** La liste part au service client.

#### La preuve du SCD 2 — la capture la plus parlante du projet

| session_id | montant | offre | periode |
|---|---|---|---|
| `SES-2503-0198211` (mars 2025) | 28,66 EUR | **ESSENTIEL** | 2024-05-20 → 2025-05-02 |
| `SES-2505-0230462` (mai 2025) | 17,57 EUR | **PLUS** | 2025-05-02 → (courante) |

Meme abonne `AB-000027`. Sans l'historisation du 4.4, les deux sessions seraient
rattachees a son offre **actuelle** (PLUS) : la session de mars serait recalculee au
tarif PLUS, et on declarerait **fausse une facture juste**.

#### Pourquoi `dim_abonne` fait 13 829 et non 13 830

13 828 periodes + 2 membres speciaux devrait donner 13 830. Il en manque une :
la procedure joint `silver_abonnes_offres` a `silver_abonnes`, et **`AB-012086`
n'existe que dans l'historique** — c'est l'abonne fictif cree par la demonstration
de mise a jour SCD 2 du 4.4. La jointure interne l'ecarte. 13 827 + 2 = 13 829.

Ce n'est pas un defaut : une version d'offre sans abonne correspondant n'a pas sa
place dans une dimension. Mais il fallait savoir l'expliquer plutot que de constater
l'ecart.

---

### 💰 Le resultat metier : la marge sur l'energie

| Mesure | Valeur |
|---|---|
| Sessions avec marge calculee | **379 236** |
| Chiffre d'affaires HT | **4 964 513 EUR** |
| Cout de l'energie achetee | **693 615 EUR** |
| **Marge sur l'energie** | **4 270 899 EUR** (86,0 % du CA HT) |

La formule, a savoir expliquer :

```
CA HT               = montant TTC / 1,2                 (TVA 20 %)
Cout de l'energie   = kWh x prix spot du MWh / 1 000
Marge sur l'energie = CA HT - cout de l'energie
```

Le prix spot est le prix de **gros** de l'electricite en France, heure par heure,
hors taxes. Chaque session est valorisee au prix de **son heure de debut**.

#### ⚠️ CE QU'IL FAUT DIRE HONNETEMENT A LA DIRECTION

**Ces 4 270 899 EUR ne sont PAS la marge de l'entreprise.** C'est la marge sur l'achat
d'energie, et rien d'autre. Il manque :

| Poste absent du calcul | Ordre de grandeur |
|---|---|
| Acheminement de l'electricite sur le reseau (TURPE) | non mesure |
| Taxes sur l'energie (accise, CTA) | non mesure |
| **Maintenance** | **2 203 628 EUR**, deja mesures dans `fait_maintenance` |
| Amortissement du parc de bornes | 29 086 283 EUR de valeur d'achat |
| Salaires, structure, immobilier | non mesure |

La seule maintenance absorbe deja **plus de la moitie** de cette marge. C'est pour
cela que la colonne s'appelle **`marge_energie_ht_eur`** et pas `marge`.
**Nommer honnetement une colonne fait partie du travail d'analyste :** un nom trop
court finit par etre lu comme une promesse.

**Deuxieme limite a assumer :** une session de 3 heures est valorisee au prix de sa
**premiere heure**. C'est une approximation raisonnable pour un premier modele, mais
elle doit etre dite, pas cachee.

**Troisieme limite — anomalie A5 :** 1 541 sessions n'ont pas de prix spot, a cause
des 70 heures manquantes dans la serie. **Leur marge reste vide, jamais a zero.**
Une marge a zero dirait « cette session n'a rien rapporte », ce qui est faux.
Une marge vide dit « je ne sais pas », ce qui est vrai — et ca se compte.
(1 535 autres sessions n'ont pas de montant : c'est la regle du 4.2, on n'invente
jamais une valeur manquante.)

#### La question que le modele permet enfin de poser

| Offre | Sessions | Part sessions | Marge | Part marge | Marge par kWh |
|---|---|---|---|---|---|
| **PRO_FLOTTE** | 150 485 | **39,7 %** | 1 373 946 EUR | **32,2 %** | **0,301 EUR** |
| ESSENTIEL | 86 011 | 22,7 % | 1 135 294 EUR | 26,6 % | 0,435 EUR |
| PLUS | 85 113 | 22,4 % | 894 247 EUR | 20,9 % | 0,348 EUR |
| **SANS_ABONNEMENT** | 56 869 | **15,0 %** | 859 352 EUR | **20,1 %** | **0,496 EUR** |
| INCONNU | 758 | 0,2 % | 8 061 EUR | 0,2 % | 0,350 EUR |

**Les passants font 15 % des sessions et 20 % de la marge. Les flottes font 40 % des
sessions et seulement 32 % de la marge.** La remise negociee aux flottes coute
**39 % de la marge au kWh** par rapport a un paiement par carte (0,301 contre 0,496).

**A dire avec prudence :** ce n'est pas forcement une mauvaise affaire. Un client
Pro Flotte paie un abonnement mensuel (absent de ce calcul), recharge regulierement,
remplit les bornes aux heures creuses et ne coute rien en acquisition. La bonne
formulation n'est pas « les flottes rapportent moins » mais « **a volume egal
d'energie, une flotte rapporte 39 % de moins qu'un passant — l'abonnement et la
regularite compensent-ils l'ecart ?** ». C'est une question pour la direction
commerciale, pas une conclusion d'analyste.

#### Les prix negatifs : exactement les chiffres du cours

| | Mes chiffres | Le cours |
|---|---|---|
| Sessions a prix spot negatif | **37 063** | 37 063 |
| Energie concernee | **1 146 823 kWh** | 1 146 823 |
| Euros **recus** pour acheter | **36 610 EUR** | 36 610 |

**Identiques a l'unite**, alors que je traite 20 676 sessions de moins que le cours.
Explication : les prix negatifs arrivent les midis de printemps et d'ete, quand le
solaire sature le reseau. **Janvier 2026 — le mois qui me manque — est un mois
d'hiver : il ne contient aucune heure a prix negatif.** L'ecart de volume ne touche
pas ce phenomene.

Idee marketing directement exploitable : **des promotions de recharge le dimanche
midi au printemps**, quand l'electricite est payee a NeoBorne pour etre consommee.

#### Pourquoi mes ratios sont legerement au-dessus du cours

| Offre | Moi | Cours | Ecart |
|---|---|---|---|
| SANS_ABONNEMENT | 0,496 | 0,495 | +0,001 |
| ESSENTIEL | 0,435 | 0,433 | +0,002 |
| PLUS | 0,348 | 0,347 | +0,001 |
| PRO_FLOTTE | 0,301 | 0,299 | +0,002 |
| Taux de marge global | 86,0 % | 85,6 % | +0,4 pt |

Cout moyen de l'energie par session : **1,829 EUR** chez moi contre **1,890 EUR**
dans le cours. La cause est la meme que partout : **janvier 2026 est un mois d'hiver,
donc un mois de prix spot eleves.** Ne pas le charger retire des sessions couteuses
et remonte mecaniquement la marge moyenne.

**C'est le meilleur controle du chapitre.** Les volumes sont 5 % en dessous du cours,
les ratios a 0,3 % pres — et l'ecart residuel s'explique par la saisonnalite, pas par
une erreur de calcul.

#### Les 5 sessions les plus rentables du reseau : trois effets qui s'additionnent

Premier test de la vue `v_marge_sessions`, trie par marge decroissante. Les cinq
premieres se ressemblent toutes :

| Session | Ville | Type de site | Offre | kWh | CA HT | Cout energie | Marge | Prix spot |
|---|---|---|---|---|---|---|---|---|
| SES-2505-0223717 | La Rochelle | Aire d'autoroute | SANS_ABONNEMENT | 67,7 | 42,33 | **−8,20** | **50,54** | **−121,10** |
| SES-2507-0263373 | Paris | Aire d'autoroute | SANS_ABONNEMENT | 68,2 | 42,63 | −4,57 | 47,20 | −67,02 |
| SES-2507-0275266 | Toulouse | Aire d'autoroute | SANS_ABONNEMENT | 69,5 | 43,41 | −1,75 | 45,16 | −25,20 |
| SES-2507-0269716 | Montpellier | Aire d'autoroute | SANS_ABONNEMENT | 67,4 | 42,11 | −2,77 | 44,88 | −41,12 |
| SES-2506-0241368 | Lille | Aire d'autoroute | SANS_ABONNEMENT | 67,5 | 42,19 | −2,32 | 44,52 | −34,42 |

**Les cinq ont exactement le meme profil**, et ce n'est pas un hasard : **trois effets
s'additionnent**.

1. **Le tarif le plus eleve** : `SANS_ABONNEMENT` sur une borne `DC_HPC`, c'est-a-dire
   un passant qui paie par carte sur une borne ultra-rapide. Aucune remise.
2. **Le volume** : une aire d'autoroute, donc une grosse recharge (67 a 69 kWh), pres
   du maximum d'une batterie de voiture.
3. **Le cout negatif** : toutes les cinq tombent sur une **heure a prix spot negatif**
   (jusqu'a −121,10 EUR/MWh a La Rochelle). NeoBorne a ete **payee 8,20 EUR** pour
   acheter l'electricite de cette session.

Resultat : une marge de **50,54 EUR sur une session facturee 42,33 EUR HT**.
La marge depasse le chiffre d'affaires, parce que le cout est negatif.

Toutes en mai, juin et juillet 2025, toutes en heures pleines (`HP`) : ce sont les
midis de printemps et d'ete ou le solaire sature le reseau.

**Ce que ca dit au metier :** le creneau le plus rentable du reseau est
**l'autoroute, en journee, au printemps, pour un client de passage**. C'est
exactement l'inverse de l'intuition courante, qui voudrait qu'un abonne fidele
rapporte plus qu'un passant.

### Captures prises (module 5)

| Fichier | Contenu |
|---|---|
| `22_schema_gold_constellation.png` | Le schema en etoile : 2 faits, 5 dimensions |
| `23_gold_bilan_7_tables.png` | Le bilan de `charger_gold` |
| `24_scd2_meme_abonne_deux_offres.png` | **La preuve du SCD 2** |
| `25_marge_energie_totale.png` | 4 270 899 EUR de marge sur l'energie |
| `26_marge_par_kwh_par_offre.png` | **Le resultat metier** |
| `27_prix_spot_negatifs.png` | 36 610 EUR recus pour acheter de l'electricite |

### SM_NeoBorne — le modele semantique en Direct Lake (5.3, 16/12/2026)

Modele semantique **Direct Lake sur OneLake**, 7 tables, 7 relations en `*:1` filtre
unique, `dim_date` marquee comme table de dates, cles masquees, categories
geographiques posees, 4 mesures DAX.

`EVALUATE TABLETRAITS()` : **les 7 tables en `DirectLake`, `DirectLakeFallbackInfo` vide.**
Aucune ne quitte le mode Direct Lake.

#### Pourquoi Direct Lake sur OneLake plutot que sur SQL

| | Direct Lake sur SQL | Direct Lake sur OneLake |
|---|---|---|
| Si une condition casse | **Bascule en silence en DirectQuery** | La requete **echoue avec un message** |
| Consequence | Le rapport devient lent, personne ne sait pourquoi | On le voit tout de suite |

Plus brutal, mais honnete. Le choix retenu.

La vue `v_marge_sessions` est volontairement **exclue du modele** : une vue SQL n'est
pas une table Delta, elle ferait sortir le modele du Direct Lake. Elle reste un outil
pour les analystes SQL.

#### La ligne `-1` de dim_date : quand une regle de modelisation se heurte a l'outil

Power BI exige qu'une table de dates ait une colonne de date **sans vide et sans trou**.
La ligne `-1 / Inconnu` posee au 5.2 la bloque. Verification prealable : **0 session et
0 intervention** ne pointent vers une date absente — la ligne peut donc partir.
`dim_date` passe de 1 097 a **1 096** jours, du 01/01/2024 au 31/12/2026.

**La lecon :** une regle de modelisation (« un membre inconnu dans chaque dimension »)
se confronte toujours aux contraintes de l'outil. On ne l'applique pas par reflexe :
on verifie qu'aucun fait n'en a besoin, et on documente la derogation.

#### Controle A — par annee

| annee | Sessions | Energie kWh | Marge EUR |
|---|---|---|---|
| 2024 | **156 593** | 4 760 198,04 | 1 691 908,20 |
| 2025 | **225 719** | 6 827 616,75 | 2 578 990,32 |
| **Total** | **382 312** | **11 587 814,79** | **4 270 898,52** |

Identiques au bilan du 5.2, au centime. Le modele semantique ne transforme rien.

**Detail remarquable :** mon annee 2024 vaut **156 593**, soit **exactement** le chiffre
du cours. Mon 2025 vaut 225 719 contre 225 727 : **8 sessions de moins**, et pas une de
plus. Ce sont exactement les 8 lignes de quarantaine supplementaires relevees au 4.3
(3 205 contre 3 197) — toutes en 2025. L'ecart est trace de bout en bout, du bronze au
modele semantique.

#### Controle B — par type de site : le meilleur resultat metier du projet

| Type de site | Sessions | Part | Marge | Part | Interventions | Part |
|---|---|---|---|---|---|---|
| **Aire d'autoroute** | 253 047 | **66,2 %** | 3 198 403 EUR | **74,9 %** | 2 623 | **39,0 %** |
| Centre commercial | 69 332 | 18,1 % | 664 280 EUR | 15,6 % | 1 625 | 24,1 % |
| Parking urbain | 36 349 | 9,5 % | 241 310 EUR | 5,7 % | 1 317 | 19,6 % |
| Hotel | 16 366 | 4,3 % | 116 697 EUR | 2,7 % | 648 | 9,6 % |
| Site entreprise | 7 218 | 1,9 % | 50 210 EUR | 1,2 % | 516 | 7,7 % |
| **Total** | **382 312** | 100 % | **4 270 899 EUR** | 100 % | **6 729** | 100 % |

Les deux totaux tombent exactement : 382 312 sessions et 6 729 interventions.
Aucune ligne vide — chaque cle de fait trouve sa dimension.

**Les interventions sont identiques a celles du cours** (2 623 / 1 625 / 1 317 / 648 /
516), puisque `fait_maintenance` compte 6 729 lignes dans les deux cas. Seules les
sessions sont ~5 % en dessous.

##### Ce que ces chiffres disent, et qu'aucune table silver ne pouvait dire

| Type de site | Marge par session | Interventions pour 1 000 sessions | Marge par intervention |
|---|---|---|---|
| **Aire d'autoroute** | **12,64 EUR** | **10,4** | **1 219 EUR** |
| Centre commercial | 9,58 EUR | 23,4 | 409 EUR |
| Hotel | 7,13 EUR | 39,6 | 180 EUR |
| Site entreprise | 6,96 EUR | **71,5** | **97 EUR** |
| Parking urbain | 6,64 EUR | 36,2 | 183 EUR |

**L'aire d'autoroute gagne sur les deux tableaux a la fois** : la marge par session la
plus elevee (12,64 EUR) **et** le taux de panne le plus bas (10,4 interventions pour
1 000 sessions). Elle genere 1 219 EUR de marge par intervention de maintenance.

**Le site entreprise est a l'oppose exact** : la marge par session la plus faible
(6,96 EUR) et un taux de panne **7 fois superieur** (71,5 pour 1 000). Chaque
intervention n'est « couverte » que par 97 EUR de marge — **12 fois moins** que sur
autoroute.

**Pourquoi c'est la demonstration du modele en etoile.** Cette lecture croise
`fait_sessions` et `fait_maintenance` **sans aucune relation entre les deux faits** :
elle passe par `dim_point_de_charge`, la dimension partagee posee au 5.1. C'est
exactement ce que la matrice en bus promettait, et ca ne se calcule dans aucune table
silver.

**A dire avec prudence :** ces chiffres ne disent pas qu'il faut fermer les sites
entreprise. Ils disent **ou regarder** : pourquoi 7 fois plus de pannes sur ces bornes ?
Materiel different, usage plus intensif, maintenance preventive mal calibree ?
`dim_panne` et sa colonne `famille` permettent desormais de repondre — c'est la
question suivante, pas la conclusion.

#### Captures (5.3)

| Fichier | Contenu |
|---|---|
| `28_tabletraits_direct_lake.png` | Les 7 tables en Direct Lake, sans bascule |
| `29_dax_sessions_par_annee.png` | 382 312 sessions, 4 270 899 EUR — identiques au 5.2 |
| `30_dax_par_type_de_site.png` | **Sessions, marge et pannes par type de site** |
| `31_rapport_caen_dimension_partagee.png` | **Un clic sur Caen filtre les deux faits** |

#### Le test final : un clic, deux faits

Rapport d'une page : un segment sur `dim_point_de_charge[ville]`, une carte `Sessions`,
une carte `Interventions`. Selection de **Caen** : les deux cartes passent de
382 312 / 6 729 a **~4 000 sessions / 144 interventions**.

**Les deux ont bouge ensemble.** Le filtre est parti de la dimension et est descendu
vers les deux tables de faits, **sans aucune relation entre elles**. C'est la
demonstration la plus simple et la plus visuelle de la constellation du 5.1 — et c'est
ce qui permettra de calculer un taux de disponibilite par station au module 7.

#### Point ouvert : le « (Vide) » du segment

Le segment sur `ville` affiche une entree « (Vide) » en plus des 29 villes et du membre
« Inconnue ». Verifie : **`points_sans_ville = 0`** dans `dim_point_de_charge`, et les
180 stations du GeoJSON ont toutes une ville. Ce n'est donc pas une anomalie de donnees
mais la **ligne vide automatique de Power BI**, ajoutee a une dimension quand une table
de fait porte une cle absente de celle-ci.

Cosmetique : dans un rapport livre, on la masque par un filtre de niveau visuel.
A trancher si le temps le permet.

### Les 10 mesures DAX et le modele AI-ready (5.4, 16/12/2026)

11 mesures au total (4 renommees + 7 creees + `Heures disponibles` masquee), rangees en
3 dossiers (Activite, Finance, Exploitation), **toutes avec un format et une
description**. Tables et colonnes renommees en langage metier, colonnes de chiffres et
de tri masquees.

**Partie Copilot non faite** : « Preparer les donnees pour l'IA » exige une capacite
payante (F2+ ou P1+). Le cours le dit, la doc Microsoft le confirme, et le locataire est
celui de l'employeur — les reglages ne sont pas accessibles. Le reste du chapitre
(noms, descriptions, masquage) est fait et sert autant aux humains qu'a une IA.

#### Evolution du chiffre d'affaires

| Annee | CA TTC | CA N-1 | Evolution |
|---|---|---|---|
| 2024 | **2 378 330,11 EUR** | — | — |
| 2025 | **3 603 425,99 EUR** | 2 378 330,11 EUR | **+51,5 %** |
| 2026 | — | 3 603 425,99 EUR | — (corrige) |

Mon CA 2024 est **au centime celui du cours** (2 378 330). Mon 2025 est a **201 EUR**
du sien : les 8 sessions de quarantaine supplementaires. La chaine est coherente du
fichier bronze jusqu'a la mesure DAX.

#### ⚠️ Un defaut de la mesure du cours, revele par mes donnees

La mesure `Evolution du CA vs N-1` affichait **−1, soit −100 %, sur l'annee 2026**.
Mon calendrier va jusqu'au 31/12/2026 mais je n'ai aucune session en 2026 : la mesure
calculait `(vide − 3 603 426) / 3 603 426`. Dans un rapport, un directeur aurait lu
« chiffre d'affaires 2026 : −100 % ».

Le cours ne rencontre pas le probleme parce qu'il a janvier 2026. Correction :

```dax
Evolution du CA vs N-1 =
IF (
    NOT ISBLANK ( [Chiffre d'affaires TTC] ),
    DIVIDE ( [Chiffre d'affaires TTC] - [Chiffre d'affaires TTC N-1], [Chiffre d'affaires TTC N-1] )
)
```

Meme principe que partout dans ce projet : **une valeur inconnue reste vide, elle ne
devient jamais un chiffre.** Comme les 1 541 marges sans prix spot du 5.2.

---

### 🔍 La trouvaille du chapitre : les bornes Amperio

| Constructeur | Points | Disponibilite | **Indisponibilite** | Taux d'utilisation |
|---|---|---|---|---|
| EkoCharge | 242 | 99,33 % | 0,67 % | 2,93 % |
| Voltaris | 364 | 99,29 % | 0,71 % | 2,96 % |
| Nordwatt | 245 | 99,29 % | 0,71 % | 3,11 % |
| **Amperio** | **194** | **96,58 %** | **3,42 %** | **3,03 %** |

**Les 194 bornes Amperio passent 4,9 fois plus de temps en panne que celles des trois
autres constructeurs** (3,42 % contre 0,70 % en moyenne).

**Et ce n'est pas un effet de l'usage.** Le taux d'utilisation d'Amperio (3,03 %) est
exactement la moyenne des trois autres (3,00 %). Ces bornes ne sont ni plus ni moins
sollicitees : **elles tombent simplement plus souvent en panne.**

C'est une question directe pour le service achats et pour le constructeur. Et elle ne
se posait dans aucune table silver : il a fallu croiser `fait_maintenance` et
`dim_point_de_charge`, puis rapporter la duree des pannes aux heures d'ouverture.

#### Un defaut de la mesure `Disponibilite`, mesure et quantifie

Mes quatre chiffres sont systematiquement sous ceux du cours :

| Constructeur | Mon indispo | Indispo du cours | Rapport |
|---|---|---|---|
| Voltaris | 0,71 % | 0,68 % | x1,044 |
| EkoCharge | 0,67 % | 0,64 % | x1,047 |
| Amperio | 3,42 % | 3,26 % | x1,049 |
| Nordwatt | 0,71 % | 0,68 % | x1,044 |

**Un ecart identique de +4,5 % sur les quatre.** Ce n'est donc pas du bruit, c'est
systematique — et la cause est dans la mesure :

- `Heures disponibles` s'arrete au **31/12/2025**, dernier jour de mes sessions
  (`MAX(fait_sessions[debut_utc])`) ;
- mais `SUM(fait_maintenance[duree_h])` compte **toutes** les interventions
  correctives, **y compris celles de janvier 2026** — `fait_maintenance` va jusque-la.

Le numerateur couvre 25 mois, le denominateur 24. **25/24 = 1,0417**, soit exactement
l'ordre de grandeur mesure.

**La mesure melange deux fenetres temporelles.** Correction possible : prendre le
maximum des deux faits dans `DernierJour`, ou filtrer la maintenance sur la meme fenetre.
Le classement entre constructeurs n'est pas affecte — le biais est le meme partout —
mais le niveau absolu de disponibilite est legerement pessimiste.

### Captures (5.4)

| Fichier | Contenu |
|---|---|
| `32_disponibilite_par_constructeur.png` | **Amperio a 96,58 % contre 99,3 % pour les autres** |
| `33_evolution_ca_annuelle.png` | +51,5 % en 2025, et la ligne 2026 corrigee |

## Module 6 — Orchestration et versionnement

- Chiffres (duree du pipeline complet) :
- Blocage rencontre / solution :
- Ecrit par moi :
- Capture prise :

## Module 7 — Restitution Power BI

### RPT_Pilotage — trois pages, trois questions (7.1, 16/12/2026)

Rapport **leger** (thin report) branche sur `SM_NeoBorne` : il ne contient **aucune
donnee, aucune relation, aucune mesure**. Toute la logique reste dans le modele
partage, ce qui garantit que tous les rapports de l'entreprise disent le meme
chiffre d'affaires.

4 mesures de fiabilite ajoutees au modele (dossier Exploitation), toutes avec format
et description : `Nombre de pannes`, `Pannes par point`, `Duree moyenne de panne (h)`,
`Cout de maintenance`. Leurs quatre valeurs sont **identiques au cours**
(3 032 · 2,90 · 63,11 h · 2 203 628,19 EUR), puisque `fait_maintenance` compte les
memes 6 729 lignes.

#### Page 1 — Ventes

| Mesure | Valeur |
|---|---|
| Chiffre d'affaires TTC | **5 981 756 EUR** |
| Nombre de sessions | **382 312** |
| Energie delivree | **11,6 M kWh** |
| Marge energie HT | **4,27 M EUR** |

| Type de site | CA | Part |
|---|---|---|
| **Aire d'autoroute** | 4 401 460 EUR | **73,6 %** |
| Centre commercial | 944 679 EUR | 15,8 % |
| Parking urbain | 364 651 EUR | 6,1 % |
| Hotel | 188 161 EUR | 3,1 % |
| Site entreprise | 82 805 EUR | 1,4 % |

**Deux lectures que la page rend evidentes :**

1. **La saisonnalite.** La courbe culmine en aout 2024 et en aout 2025 — parce que
   l'autoroute fait les trois quarts du chiffre d'affaires, et que l'autoroute, c'est
   les departs en vacances.
2. **La concentration.** Les **10 premieres stations, soit 5,6 % du reseau, font
   27,4 % du chiffre d'affaires** (1 639 594 EUR). Huit des dix sont des aires
   d'autoroute.

#### Page 2 — Fiabilite

| Mesure | Valeur |
|---|---|
| Disponibilite | 98,80 % |
| Nombre de pannes | 3 032 |
| Duree moyenne de panne | 63,1 h |
| Cout de maintenance | 2 203 628 EUR |

La panne la plus frequente : **defaut de communication avec le superviseur, 746 cas**
— soit un quart des pannes correctives. C'est un probleme reseau, pas materiel.

Et la demonstration centrale du rapport, en deux graphiques cote a cote :
**Amperio, 96,58 % de disponibilite et 5,91 pannes par borne**, contre 2,10 a 2,28
pour les trois autres constructeurs.

#### Page 3 — Marge

| Mesure | Valeur |
|---|---|
| Marge energie HT | 4 270 899 EUR |
| Marge energie par kWh | 0,372 EUR |
| Prix moyen HT par kWh | 0,430 EUR |

Marge par kWh : carte bancaire 0,496 · Essentiel 0,435 · Plus 0,348 · Pro Flotte 0,301.
Par puissance : DC_HPC 0,410 · DC_50 0,326 · AC 0,232.

**Plus la borne est rapide, plus la marge au kWh est elevee** — ce qui se superpose
exactement au constat de la page Ventes : l'autoroute, equipee en DC_HPC, est le
segment le plus rentable du reseau.

---

### Les corrections apportees au rapport

Ce que la construction a revele, au-dela de la mise en forme :

| Probleme | Cause | Correction |
|---|---|---|
| Carte « Evolution du CA vs N-1 » a **0,00 %** | Sans filtre de date, `SAMEPERIODLASTYEAR` decale **toute** la plage d'un an : le total se compare a lui-meme | Carte remplacee par `Marge energie HT` ; l'evolution ne se lit que dans un visuel decoupe par annee |
| Courbe prolongee jusqu'a **2026-12** | Le calendrier va jusqu'a fin 2026, les sessions s'arretent fin 2025 | Filtre **de visuel** sur l'annee — surtout pas de filtre de rapport, qui aurait ampute la maintenance de janvier 2026 et fausse la page Fiabilite |
| « (Vide) » dans les segments et le graphique constructeur | Le membre `-1 / Inconnu` n'a ni ville ni constructeur | Filtres de visuel |
| Top 10 non trie | Le filtre Top N ne trie pas l'affichage | Clic sur l'en-tete de colonne |
| Euro tantot prefixe, tantot suffixe | Formats de mesure incoherents **dans le modele** | Harmonises dans `SM_NeoBorne` — donc valable pour tous les rapports futurs |

**Un choix assume :** la barre « Offre inconnue » (0,350 EUR, 758 sessions a badge non
reconnu, 0,2 % du total) est **conservee** dans le graphique par offre. Elle rappelle
qu'une petite part des sessions n'est rattachee a aucun contrat.

### Le theme

Theme Power BI personnalise (`mon_travail/powerbi/theme_neoborne.json`) : palette
categorielle de 8 teintes **validee** sur les criteres d'accessibilite — bande de
luminosite, saturation, separation pour les daltoniens (delta E 11,8 pour un seuil de 8)
et lisibilite en vision normale (20,5 pour un seuil de 15). Bordures hairline a la place
des bordures noires epaisses, quadrillage recessif, axes en encre secondaire.

### Captures (module 7)

| Fichier | Contenu |
|---|---|
| `34_rpt_pilotage_ventes.png` | Page Ventes |
| `35_rpt_pilotage_fiabilite.png` | Page Fiabilite — **la demonstration Amperio** |
| `36_rpt_pilotage_marge.png` | Page Marge |



- Chiffres :
- Blocage rencontre / solution :
- Ecrit par moi :
- Capture prise :

## Module 8 — Prevision et analyse des avis

- Chiffres (qualite du modele, horizon) :
- Blocage rencontre / solution :
- Ecrit par moi :
- Capture prise :

---

## Les 5 questions de la direction — mes reponses finales

1. Pilotage (combien, ou, quand, a qui) :
2. Fiabilite (pannes, cout) :
3. Rentabilite (marge energie) :
4. Prevision (kWh a 14 jours) :
5. Voix du client (reproches) :

---

## Idees pour le post LinkedIn

-
