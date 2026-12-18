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
