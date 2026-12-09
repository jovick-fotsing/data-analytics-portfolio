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
