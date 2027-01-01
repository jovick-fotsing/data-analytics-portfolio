# Journal technique

Problèmes rencontrés au fil du projet : symptôme → cause → solution.

---

## Phase 0 — Étude du marché

| # | Problème | Cause | Solution |
|---|---|---|---|
| 1 | Pour la plupart des offres Indeed, seuls les 300 premiers caractères de la description étaient disponibles | Les résultats de recherche ne renvoient qu'un extrait | Lecture du texte complet de chaque offre, offre par offre |
| 2 | Les offres LinkedIn ne pouvaient pas être lues automatiquement | Le site bloque la lecture automatique | Utilisation des résumés déjà collectés lors de la recherche, signalée comme limite |
| 3 | Une même annonce Natixis comptée trois fois (dont une sous le nom AEW) | Annonce republiée sous plusieurs entités et liens | Comparaison des textes, doublons marqués et exclus des calculs |
| 4 | Certaines offres mal classées « client final » (ex. Segula, société de conseil en ingénierie) | Erreur de l'outil d'extraction automatique | Relecture et correction manuelle de 4 classements |
| 5 | Power BI apparaissait plus demandé qu'il ne l'est | Une requête de recherche (« Data Analyst BI ») attirait les offres Power BI | Fréquences comparées avec et sans ces offres, et sur les seuls clients finaux |
| 6 | Peu d'offres trouvées chez SNCF, Saint-Gobain, Renault, TotalEnergies, Veolia | Sites carrières illisibles pour l'outil, ou offres de plus de 60 jours | Recherches ciblées par secteur sur Indeed ; limite documentée |
| 7 | Premier sujet retenu (bornes de recharge) trop proche d'un projet de formation en cours sur le même thème | Comparaison faite avec les projets publiés seulement, pas avec les projets en cours | Sujet remplacé par la qualité de l'eau du robinet ; la grille de ressemblance inclut désormais tous les projets, publiés ou en cours |

---

## Phase 1 — Validation des données

| # | Problème | Cause | Solution |
|---|---|---|---|
| 1 | Accents illisibles dans PowerShell (« qualitÃ© ») | Fichiers en UTF-8 lus avec un autre encodage | Lecture Python avec `encoding="utf-8"` ; `-Encoding UTF8` dans PowerShell |
| 2 | Risque de perte des zéros en tête des codes (`001` → `1`) | Conversion automatique en nombre | Lecture de toutes les colonnes en texte (`dtype=str`) |
| 3 | Plus de lignes que de prélèvements dans PLV (5 243 pour 3 586) | Un prélèvement est répété pour chaque réseau qu'il concerne (première explication « par commune » fausse, corrigée en phase 4) | Compter les `referenceprel` distincts |
| 4 | Colonnes très incomplètes (jusqu'à 73 % de vides) | Manquants structurels : réseau amont, seuils réglementaires absents pour certains paramètres | Documentés et conservés ; `libwebparametre` (100 % vide) supprimée |
| 5 | 17,8 % de non-conformités « chimiques » qui semblaient alarmantes | Confusion entre limites de qualité (sanitaires) et références de qualité (fonctionnement) | Lecture séparée des deux familles, d'après les définitions officielles |
| 6 | 0,09 % de communes introuvables à l'INSEE, mais 5 % de population non rattachée | Paris, Lyon, Marseille découpées en arrondissements à l'INSEE ; communes nouvelles | Correction prévue en phase 4 (agrégation des arrondissements, table des communes déléguées) |
| 7 | Quota BigQuery Sandbox de 10 GiB à vie, tables expirées après 60 jours | Limites du mode gratuit | Traitement en local (Python, Parquet), seules les tables finales vont dans BigQuery |

---

## Phase 2 — Cadrage fonctionnel

| # | Problème | Cause | Solution |
|---|---|---|---|
| 1 | Hypothèses impossibles à trancher (« les petits réseaux ont plus de problèmes ») | Aucun seuil de confirmation fixé à l'avance | Chaque hypothèse reçoit un seuil chiffré avant toute analyse (ex. « au moins 2 fois plus ») |
| 2 | Comparer des nombres de dépassements entre réseaux de tailles très différentes | Un grand réseau est plus contrôlé, donc a mécaniquement plus de dépassements | Raisonner en taux (dépassements ÷ prélèvements contrôlés), jamais en nombres seuls |
| 3 | Critères de priorité confondus avec des analyses générales | « Comparer les régions » ou « regarder la saison » décrivent une tendance, pas un classement réseau par réseau | Grille de tri appliquée à chaque réseau : score sur 100 avec 4 critères pondérés |
| 4 | Un petit réseau dangereux risquait de disparaître du classement, écrasé par le critère population | Un score unique mélange deux décisions différentes | Deux listes : alerte sanitaire (toutes tailles) et investissement 2027 (score) |
| 5 | Critères dans des unités différentes (taux en %, habitants de 50 à 500 000) | Impossible de les additionner tels quels | Conversion de chaque critère en rang centile (0 à 100) avant pondération |
| 6 | Taux extrêmes sur des réseaux très peu contrôlés (1 dépassement sur 2 prélèvements = 50 %) | Effet des petits échantillons | Réseaux de moins de 12 prélèvements sur 3 ans exclus du score, listés à part |
| 7 | Population comptée deux fois pour les communes desservies par plusieurs réseaux (19 % des communes) | La part d'eau fournie par chaque réseau n'est pas connue | Répartition à parts égales entre réseaux (approximation documentée) ; communes distinctes pour la population exposée |
| 8 | Risque qu'un filtre région modifie aussi la moyenne France dans le tableau de bord | Comportement par défaut des filtres Power BI | Règle écrite dans la maquette et test de recette dédié (R09) |

---

## Phase 3 — Conception technique

| # | Problème | Cause | Solution |
|---|---|---|---|
| 1 | Hésitation sur le rôle du Parquet (stockage brut ou couche préparée ?) | Les couches raw, staging et marts n'étaient pas définies | Raw = fichiers d'origine intacts ; Parquet seulement pour staging et marts |
| 2 | Transformations prévues en SQL dans BigQuery | Réflexe « tout dans l'entrepôt » | Nettoyage en Python en local : le Sandbox n'offre que 10 GiB de stockage à vie, les CSV bruts (~2 Go par an) n'y vont jamais |
| 3 | Un seul grain « analyse » envisagé pour la table de faits | Le taux par paramètre exige le détail par analyse | Constellation : un fait par prélèvement (la plupart des KPI) et un fait par analyse limité aux paramètres avec limite de qualité (taux par paramètre, PFAS) |
| 4 | Un réseau peut desservir des communes de plusieurs régions | Relation réseau ↔ commune « plusieurs à plusieurs » | Table pont avec poids de population ; région principale = région où le réseau dessert le plus d'habitants |
| 5 | Les vues BigQuery disparaissent aussi après 60 jours en mode Sandbox | Expiration par défaut des tables, vues et partitions | Code SQL des vues versionné dans `src/sql/` pour les recréer |
| 6 | L'identifiant d'un projet GCP doit être unique au monde | Règle Google Cloud | Identifiant vérifié à la création (`p07-qualite-eau`, disponible) et noté pour le code |

---

## Phase 4 — Ingestion et préparation (sprint S1)

| # | Problème | Cause | Solution |
|---|---|---|---|
| 1 | Adresse des fichiers de data.gouv.fr différente à chaque mise à jour | L'adresse contient la date de mise en ligne | Le script interroge l'API du jeu de données et cherche le fichier par son nom |
| 2 | Risque de fichier téléchargé à moitié ou abîmé | Coupure réseau | Téléchargement dans un fichier `.part` renommé à la fin, contrôle de l'empreinte sha1 publiée et de l'intégrité du ZIP |
| 3 | Documentation officielle illisible par l'outil d'assistance | Lecture automatique bloquée par le site | Téléchargement manuel du PDF |
| 4 | Explication de la phase 1 fausse : un prélèvement n'est pas répété « par commune » mais « par réseau » | Hypothèse non vérifiée dans la documentation | Correction dans l'audit, le journal et le dictionnaire ; grain de `fait_prelevement` = prélèvement × réseau |
| 5 | Code de conformité « D » inconnu (2 271 lignes) | Absent du dictionnaire | Documentation : « conforme sous dérogation » ; décision du sponsor de le compter non conforme, avec drapeau séparé |
| 6 | Limites de qualité stockées en texte (« <=0,1 µg/L », « >=6,5 et <=9 unité pH ») | Format de la source | Découpage en minimum, maximum et unité ; contrôle de cohérence d'unité (0 écart) |
| 7 | 2 couples prélèvement × réseau en double en 2025, avec des lignes différentes | Origine inconnue côté source | Mise en quarantaine (fichier à part), une seule ligne conservée |
| 8 | 20,9 millions d'analyses avec limite, au lieu des « quelques millions » estimés | Estimation de la phase 3 trop basse | `fait_analyse_limite` remplacée par `fait_depassement` (89 099 lignes) et `agg_analyses_limite` (239 825 lignes) |
| 9 | Paramètres mal classés (Fluopicolide en microbiologie, chlorure de vinyle en pesticides…) | Règles par fragment de mot (« COLI ») et accents | Relecture humaine, règles v2 (mots entiers, sans accents, famille Radioactivité) |
| 10 | Test R08 en échec (détail 78 193 / agrégat 78 199) | Le test fusionnait deux analyses d'un même paramètre dans un même prélèvement | Clé de comptage = prélèvement + paramètre + référence d'analyse + valeur ; 9 analyses répétées trouvées, R08 au vert |
| 11 | Mise à jour de pip refusée (« Accès refusé ») | Python installé pour tout l'ordinateur | Sans objet : pyarrow était déjà installé |
| 12 | 90,2 Mo occupés dans BigQuery pour 12,6 Mo de Parquet | BigQuery mesure le volume non compressé | Suivi du volume à chaque chargement (`audit/chargements_bigquery.csv`) : 0,84 % du quota gratuit |
| 13 | Tables et vues supprimées automatiquement au bout de 60 jours (Sandbox) | Règle du mode gratuit | Rechargement par script ; code SQL des vues versionné dans `src/sql/` |
| 14 | Résultats BigQuery impossibles à lire en tableau Python | Module `db-dtypes` manquant | `python -m pip install db-dtypes` |
| 15 | Poids du score et liste des régions recopiés dans le SQL | Risque d'écart entre Python et SQL | Valeurs `{entre accolades}` dans les fichiers SQL, remplies depuis `config.py` |

## Phase 5 — Analyse

| # | Problème | Cause | Solution |
|---|---|---|---|
| 1 | Les pesticides pèsent 59,7 % des analyses non conformes mais 49,8 % des prélèvements non conformes | Un même prélèvement peut dépasser la limite pour plusieurs pesticides à la fois | Unité de comptage fixée au prélèvement (ce qu'une personne boit), le décompte par analyse reste en complément |
| 2 | Population totale par classe de taille à 69,3 millions au lieu de 68,0 | `dim_reseau` garde la population de la dernière année connue de chaque réseau | Écart de 2 % documenté comme limite ; les totaux officiels viennent du contrôle R06 |
| 3 | Taux bruts du portefeuille et du reste de la France pas comparables | Les deux périmètres n'ont pas la même part de petits réseaux | Standardisation directe sur la structure de tailles de la France entière (H3) |
| 4 | Comparaisons d'une année sur l'autre faussées pour les pesticides | Des métabolites (chloridazone, chlorothalonil) ont été ajoutés au contrôle en 2022-2023 : on ne trouve que ce qu'on cherche | Pas de conclusion sur une « hausse des pesticides » ; limite écrite dans H2 |
| 5 | Le pic bactériologique tombe en septembre-octobre, hors de l'« été » défini en phase 2 (juin à septembre) | Découpage des saisons fixé avant de voir les données | Seuil d'origine conservé pour le verdict ; période à risque réelle (juin à novembre) indiquée dans la recommandation |
| 6 | Graphique BigQuery illisible pour la courbe mensuelle | Volumes (60 000) et taux (3 %) sur le même axe | Capture du tableau à la place ; vraie courbe prévue dans Power BI |
| 7 | H5 : aucun lien entre références et limites, et même un lien inversé chez les réseaux moyens | Limites dépassées souvent dues aux pesticides (ressource), qui n'ont pas de référence associée | Test refait en bactériologie seule (H5c) |
| 8 | H5c : rapport de 35 sur la même période | Un même prélèvement contaminé déclenche souvent référence et limite à la fois | Test « avant → après » : groupes sur 2023, résultat sur 2024-2025 |
| 9 | Médiane des références bactériologiques à 0 % en 2023 | Plus de la moitié des réseaux n'a aucun dépassement de référence | Groupe A lu comme « au moins un dépassement » et effectifs affichés pour chaque groupe |
| 10 | Rapport d'annonce de H5c (4,12) gonflé | Le groupe « orange » contenait des réseaux qui avaient déjà dépassé une limite | Trois groupes séparés (déjà rouge, orange seul, rien) dans H5d : il reste 2,2 |
| 11 | Rapport de 1,81 chez les grands réseaux, sous le seuil de 2 | 275 réseaux seulement et des taux très bas (0,18 % contre 0,10 %) | Pas d'exception tirée de ce chiffre ; signalé comme fragile |

## Phase 7 — Restitution

| # | Problème | Cause | Solution |
|---|---|---|---|
| 1 | Analyse de sensibilité du score prévue en phase 5 dans le dictionnaire, mais oubliée | Point noté dans les hypothèses du dictionnaire, pas dans le backlog | Repérée à la relecture, faite avant de construire la page « Où agir » |
| 2 | Erreur BigQuery « Correlated subqueries that reference other tables are not supported » | Sous-requête `(SELECT COUNT(*) FROM reference)` placée dans le SELECT d'une requête groupée | Calcul déplacé dans une étape à part (`total`), jointe avec `CROSS JOIN` |
| 3 | Le top 10 du score dépendait d'un critère disqualifié par H5 (sans lui, 8 réseaux sur 10 changent) | Critère à faible poids mais qui départage des réseaux aux notes proches | Proposition au sponsor, décision D11 (poids 45 / 33 / 22), vérification que les 8 réseaux sortants restent en alerte K13 |
| 4 | Nouveaux poids saisis dans `config.py` mais vue BigQuery inchangée | La vue est générée par `08_creer_vues.py` à partir de `config.py` | Relance du script ; le nouveau top 10 s'affiche en fin d'exécution |
| 5 | `agg_analyses_limite` non reliée aux dates ni aux régions : le filtre Année n'aurait eu aucun effet, sans message d'erreur | Pas de colonne `date_key` ; `region_code` non unique dans `dim_reseau` (une relation directe aurait été plusieurs-à-plusieurs) | `date_key` = premier jour du mois créé dans Power Query ; petite table `dim_region` (17 régions) reliée à `dim_reseau` et à `agg_analyses_limite` |
| 6 | Message « chemins ambigus entre pont_reseau_commune et dim_region » et relation `dim_reseau → dim_region` désactivée | La détection automatique a aussi relié `dim_region` à `dim_commune` : deux routes possibles pour le même filtre | Relation `dim_commune → dim_region` supprimée (le filtre Région porte sur la région principale du réseau), `dim_reseau → dim_region` activée, détection automatique des relations désactivée |
| 7 | Courbe mensuelle qui « descend » régulièrement de 7 % à 2 % | Axe `annee_mois` trié par valeur décroissante (tri par défaut du visuel), pas par date | Tri de l'axe sur `annee_mois` croissant ; toujours lire les étiquettes de l'axe avant d'interpréter une tendance |
| 8 | Décimales affichées tantôt avec un point (4.10%), tantôt avec une virgule (5,52 %) | Paramètres régionaux du fichier en anglais, texte DAX formaté en français | Paramètres régionaux du fichier réglés sur Français (France) |

