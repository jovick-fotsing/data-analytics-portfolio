# 00 · Étude du marché et choix du sujet

> **Objectif de la phase 0 :** choisir le sujet du projet à partir de données, et non d'une intuition.
> Méthode : collecter de vraies offres d'emploi récentes, mesurer les compétences les plus demandées,
> les croiser avec les compétences à renforcer, puis retenir un sujet qui les fait travailler.

*Réalisée du 6 au 8 décembre 2026.*

---

## 1. Échantillon

| Étape | Volume |
|---|---|
| Offres collectées (France, publiées depuis moins de 60 jours) | 119 annonces brutes, puis 20 offres ciblées sur les secteurs visés |
| Après retrait des doublons, stages, alternances et postes hors de France | **111 offres** |
| Après lecture du texte complet de chaque offre | **103 offres analysées** : 63 Data Analyst, 40 Product Owner / Business Analyst Data |
| Écartées lors de la lecture | 5 doublons (même annonce republiée), 2 offres expirées, 1 page illisible |

**Sources :** Indeed, LinkedIn, Welcome to the Jungle, sites carrières des employeurs (Workday, SmartRecruiters, iCIMS, Talent-Soft).
La liste complète, avec le lien de chaque offre, est dans [`phase0/offres-analysees.csv`](phase0/offres-analysees.csv).

**Champs extraits de chaque offre :** outils et technologies cités, compétences fonctionnelles, secteur,
type d'employeur (client final ou ESN/cabinet), niveau d'anglais demandé, années d'expérience demandées.

---

## 2. Résultats

### Data Analyst (63 offres)

| Compétence | Toutes les offres | Offres chez un client final (27) |
|---|---|---|
| KPI / reporting | 84 % | 78 % |
| SQL (toutes variantes) | 79 % | 89 % |
| Power BI / DAX | 60 % | 41 % |
| Recueil du besoin / ateliers | 54 % | 44 % |
| Qualité des données | 52 % | 63 % |
| Python | 40 % | 56 % |
| Excel avancé | 30 % | 48 % |
| Cloud GCP / BigQuery | 24 % | 26 % |
| Git | 22 % | 30 % |
| Gouvernance des données | 21 % | 30 % |
| Statistiques / tests | 21 % | 30 % |
| dbt | 5 % | 7 % |
| Snowflake | 6 % | 7 % |
| Databricks | 8 % | 7 % |

- **Au moins un outil cloud** (GCP, Azure, AWS, Snowflake, Databricks ou Fabric) est cité dans **38 %** des offres Data Analyst.
- **Anglais :** environ un tiers des offres demande un niveau professionnel ou courant.
- **Expérience demandée :** la valeur médiane est de **3 ans** pour Data Analyst et de **5 ans** pour Product Owner.

### Product Owner / Business Analyst Data (40 offres)

Les plus demandés : recueil du besoin, Scrum/Agile et qualité des données (62 % chacun), priorisation (60 %),
backlog (50 %), gouvernance (45 %), user stories (42 %). Côté outils : SQL (52 %), Jira (30 %), Power BI (30 %).
32 offres sur 40 viennent d'ESN ou de cabinets.

Tableau complet : [`phase0/frequences-competences.csv`](phase0/frequences-competences.csv).

### Deux observations

1. **Power BI est surtout porté par les ESN.** Chez les clients finaux, Python est cité plus souvent que Power BI (56 % contre 41 %).
   Avec 27 offres, l'écart reste une tendance : un échantillon de cette taille a une marge d'erreur importante.
2. **dbt, Snowflake et Databricks restent minoritaires** (5 à 8 % des offres Data Analyst), malgré leur visibilité sur les réseaux.

---

## 3. Matrice d'écart

**Principe :** une compétence devient un objectif du projet si elle est **fréquente** dans les offres,
si elle présente un **écart** à combler, et si elle se pratique **gratuitement**.

> Score = fréquence pondérée × écart × faisabilité gratuite
> Fréquence pondérée = 80 % offres Data Analyst + 20 % offres Product Owner (le métier de Data Analyst est la cible principale).
> Seuil : fréquence pondérée d'au moins 15 %.

| Place dans le projet | Compétences |
|---|---|
| **Objectifs du projet** | Python (analyse) · qualité des données · gouvernance (dictionnaire, règles, catalogue) · statistiques / tests · Cloud GCP / BigQuery · Git · gestion de projet · backlog léger |
| **Options si le temps le permet** | IA générative appliquée à la data · Databricks (Free Edition) · prévision / ML · Airflow · dbt |
| **Socle mobilisé** | SQL · Power BI / DAX · KPI · recueil du besoin · modélisation en étoile · recette · Scrum |

---

## 4. Sujets étudiés

Chaque piste a été comparée aux projets déjà publiés (01 déchets, 02 supply chain, 03 pilotage assurance,
04 prévision électrique, 05 retards de vols) et au projet de formation Microsoft Fabric en cours (réseau fictif de bornes de recharge).

| Sujet | Secteurs | Points forts | Limites | Ressemblance avec le portfolio |
|---|---|---|---|---|
| A — Gravité des accidents de la route (fichier national ONISR, 2005-2024) | Assurance, automobile | Données officielles volumineuses, 4 tables à relier | Pas de données d'exposition (kilomètres parcourus) | **Moyenne à élevée** : même raisonnement que le projet 05 (où, quand, météo) |
| B — Bornes de recharge et parc de voitures électriques | Énergie, automobile | Deux sources officielles à croiser, analyse géographique | Migration de la base nationale des bornes | **Élevée** : même thème que le projet de formation Fabric (réseau de bornes) |
| C — Sinistralité catastrophes naturelles par commune | Assurance | Sujet d'actualité | Indicateurs agrégés sur 1995-2019, peu de matière statistique | **Élevée** : très proche du projet 03 |
| **D — Qualité de l'eau du robinet** | **Services à l'environnement (eau), collectivités** | Données officielles très volumineuses, plusieurs tables à relier, API publique, mise à jour mensuelle | Volume à maîtriser (limites du BigQuery Sandbox) | **Faible** : aucun projet sur l'eau ; le projet 01 touche l'environnement mais avec une autre question et une autre stack |
| D2 — Émissions polluantes des sites industriels (registre GEREP) | Industrie | Secteur industriel directement ciblé | Qualité et licence des fichiers incertaines (anomalies signalées par des utilisateurs) | Faible, mais risque élevé d'échec en phase 1 |

Les secteurs banque et ferroviaire ont été écartés : pas de données ouvertes assez riches,
ou trop proches d'un projet existant.

---

## 5. Décision

**Sujet retenu : D — Qualité de l'eau du robinet en France.**

*Question de départ : où et pourquoi l'eau distribuée devient-elle non conforme (pesticides, nitrates, PFAS, bactéries),
et où un exploitant ou une collectivité doit-il investir en priorité ?*
Persona provisoire : un exploitant de réseau d'eau potable ou une collectivité. Le besoin sera précisé en phase 2 (cadrage).

**Sources pressenties :**
- [Résultats du contrôle sanitaire de l'eau distribuée commune par commune](https://www.data.gouv.fr/fr/datasets/5cf8d9ed8b4c4110294c841d) (ministère chargé de la Santé, base SISE-Eaux, mise à jour mensuelle) : prélèvements, résultats d'analyses, lien réseau de distribution ↔ commune
- [API Hub'Eau — Qualité de l'eau potable](https://hubeau.eaufrance.fr/page/api-qualite-eau-potable) : même données, accessibles par API
- Référentiels INSEE (communes, population) pour enrichir

**Points à valider en phase 1 :** licence, volume réel par année, possibilité de tout charger dans le BigQuery Sandbox,
qualité des codes (paramètres, réseaux, communes) et clés de jointure entre fichiers.

---

## 6. Limites de l'étude

- **Échantillon modeste** (103 offres) et **surreprésentation des ESN** (36 offres Data Analyst sur 63).
- **Extraction assistée par un outil automatique**, puis relue : 4 erreurs de classement corrigées à la main.
  D'autres erreurs ponctuelles restent possibles.
- **Biais de recherche :** une des requêtes (« Data Analyst BI ») favorise les offres Power BI.
- **Offres LinkedIn :** leur texte complet n'a pas pu être lu automatiquement, il provient des résumés collectés lors de la recherche.
