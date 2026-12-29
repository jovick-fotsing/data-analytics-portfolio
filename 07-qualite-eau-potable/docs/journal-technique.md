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
| 3 | Plus de lignes que de prélèvements dans PLV (5 243 pour 3 586) | Un prélèvement est répété pour chaque commune desservie | Compter les `referenceprel` distincts |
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
