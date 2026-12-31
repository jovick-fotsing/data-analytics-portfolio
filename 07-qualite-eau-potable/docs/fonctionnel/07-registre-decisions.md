# Registre des décisions

> Projet fictif AquaNova (scénario pédagogique), données publiques réelles.
> Chaque décision importante est notée ici avec sa date, sa raison et qui l'a prise. Le sponsor est Claire Martin, directrice Qualité de l'eau d'AquaNova (personnage fictif).
> Une décision n'est jamais effacée : si elle change, une nouvelle ligne la remplace et indique laquelle elle annule.

| # | Date | Décision | Raison | Décidé par | Remplace |
|---|---|---|---|---|---|
| D01 | 18/12/2026 | Périmètre : France entière, 2023 à 2025 | Trois années complètes et comparables ; la France entière sert de point de comparaison | PO | — |
| D02 | 18/12/2026 | Architecture : Python en local (Parquet), BigQuery pour les tables finales, Power BI pour la restitution | Le BigQuery gratuit est limité à 10 Gio de stockage ; les fichiers bruts (~2 Go par an) restent en local | PO | — |
| D03 | 19/12/2026 | Portefeuille simulé : Occitanie, Nouvelle-Aquitaine, Auvergne-Rhône-Alpes | Scénario AquaNova ; le reste de la France sert de comparaison | Sponsor | — |
| D04 | 20/12/2026 | Score de priorité sur 100 : gravité 40, population 30, répétition 20, fonctionnement 10 ; réseaux de moins de 12 prélèvements non classés | Choix métier ; petits échantillons trop instables | Sponsor | — |
| D05 | 20/12/2026 | Deux listes pour le comité : alerte sanitaire (au moins 3 mois avec dépassement) et investissement 2027 (top 10 du score) | Un petit réseau très touché ne doit pas disparaître derrière les grands | Sponsor | — |
| D06 | 29/12/2026 | Code « D » (conforme sous dérogation) compté comme non conforme, avec un drapeau séparé | Une dérogation reste un dépassement de limite | Sponsor | — |
| D07 | 29/12/2026 | Code « S » (sans objet) exclu des taux | Paramètre non mesuré : ni conforme, ni non conforme | PO | — |
| D08 | 29/12/2026 | Lignes douteuses mises en quarantaine (fichier à part) plutôt que supprimées en silence | Traçabilité | PO | — |
| D09 | 30/12/2026 | Table du détail des analyses remplacée par `fait_depassement` + `agg_analyses_limite` | 20,9 millions d'analyses avec limite, trop pour le stockage gratuit | PO | — |
| D10 | 31/12/2026 | Score prédictif (US4.3) reporté après le tableau de bord ; baseline à battre : l'alerte à 3 niveaux | Le tableau de bord est un Must pour le comité, le score prédictif un Could | PO | — |
| D11 | 31/12/2026 | Critère « fonctionnement » retiré du score ; nouveaux poids 45 / 33 / 22 (proportions conservées) | H5 : le taux global de références n'annonce pas les dépassements sanitaires. Analyse de sensibilité : ce critère départageait pourtant le top 10 (sans lui, 8 réseaux sur 10 changent). Condition : vérifier que les réseaux qui sortent du top 10 restent visibles sur la page « Alertes » → **vérifiée le 31/12/2026** : les 8 sont en alerte sanitaire K13 | Sponsor, sur proposition du PO | D04 (poids) |
| D12 | 31/12/2026 | Nouvel indicateur K16 (alerte bactériologique à 3 niveaux) et story US3.5 (Should) ; période à risque passée à juin-octobre (US3.4, R17) | Résultats de H5d et de H4 | PO | — |
