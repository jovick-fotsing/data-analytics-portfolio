# 07 · Qualité de l'eau du robinet en France

**Où et pourquoi l'eau distribuée devient-elle non conforme ?
Où un exploitant ou une collectivité doit-il investir en priorité ?**

> Projet en cours. Ce README sera transformé en étude de cas complète à la fin du projet.

---

## Avancement

| Phase | Statut | Livrable |
|---|---|---|
| 0 — Étude du marché et choix du sujet | ✅ Terminée (08/12/2026) | [`docs/00-etude-marche.md`](docs/00-etude-marche.md) |
| 1 — Validation des données | ✅ Terminée (18/12/2026) — **GO**, France 2023-2025 | [`docs/01-audit-donnees.md`](docs/01-audit-donnees.md) |
| 2 — Cadrage fonctionnel | ✅ Terminée (20/12/2026) | [`docs/fonctionnel/`](docs/fonctionnel/) — cadrage, hypothèses, KPI, backlog, maquette, recette |
| 3 — Conception technique | ✅ Terminée (29/12/2026) | [`docs/technique/architecture.md`](docs/technique/architecture.md) — architecture, modèle en constellation, conventions |
| 4 — Ingestion et préparation | ✅ Terminée (30/12/2026) | [`src/`](src/) — téléchargement, nettoyage, constellation, tests de qualité, chargement BigQuery, vues SQL |
| 5 — Analyse | ✅ Terminée (31/12/2026) — 5 hypothèses testées | [`docs/05-resultats-analyse.md`](docs/05-resultats-analyse.md) — requêtes dans [`analyses/`](analyses/) |
| 6 — Modélisation avancée | ⏳ Si pertinent | |
| 7 — Restitution | ⏳ À venir | `dashboard/` |

## Premiers résultats (France, 2023-2025)

- Les réseaux de **moins de 500 habitants** ont un taux de non-conformité bactériologique d'environ **30 fois** celui des réseaux de plus de 10 000 habitants (5,21 % contre 0,17 %).
- **Bactéries et pesticides** expliquent **80,5 %** des prélèvements non conformes.
- À taille de réseau égale, le portefeuille du scénario (Occitanie, Nouvelle-Aquitaine, Auvergne-Rhône-Alpes) fait **47 % de mieux** que le reste de la France : le taux brut cachait une partie de cet avantage.
- L'été est **presque 3 fois** plus à risque que l'hiver en bactériologie, avec un pic en **septembre-octobre**.
- Un dépassement de **référence** bactériologique, sans dépassement de limite, **double** le risque de dépassement de limite les deux années suivantes : base d'une alerte précoce à 3 niveaux.

Méthode, chiffres et limites : [`docs/05-resultats-analyse.md`](docs/05-resultats-analyse.md).

![Rapport été / hiver](docs/images/phase5-h4-ete-hiver.png)

## Pourquoi ce sujet

Le sujet a été choisi à partir de l'analyse de **103 offres récentes** (Data Analyst et Product Owner Data, France) :
il fait travailler les compétences les plus demandées (Python, qualité des données, gouvernance, statistiques,
BigQuery, Git) sur les données officielles du contrôle sanitaire de l'eau (plusieurs millions d'analyses par an).
Détails : [`docs/00-etude-marche.md`](docs/00-etude-marche.md).

## Cadrage (scénario)

Le besoin est porté par **AquaNova**, un exploitant d'eau **fictif** imaginé pour le projet ; les données, elles, sont réelles.
Son comité de direction doit choisir, pour 2027, la dizaine de réseaux où investir en priorité.

- **5 hypothèses testables**, avec leurs seuils fixés avant de regarder les données : [`02-questions-analytiques.md`](docs/fonctionnel/02-questions-analytiques.md)
- **16 indicateurs** définis précisément (le 16e, une alerte bactériologique à 3 niveaux, est né de l'analyse), dont un score de priorité sur 100 (gravité sanitaire, habitants, répétition ; le critère « fonctionnement » a été retiré après l'analyse) : [`03-dictionnaire-kpi.md`](docs/fonctionnel/03-dictionnaire-kpi.md)
- **12 décisions** tracées dans un [registre](docs/fonctionnel/07-registre-decisions.md)
- **17 user stories** en 4 sprints, **5 pages** de tableau de bord, **21 tests** de recette : [`04-backlog.md`](docs/fonctionnel/04-backlog.md), [`05-maquette.md`](docs/fonctionnel/05-maquette.md), [`06-plan-de-recette.md`](docs/fonctionnel/06-plan-de-recette.md)

## Données

Contrôle sanitaire de l'eau du robinet (ministère chargé de la Santé, Licence Ouverte 2.0) : environ 2 Go par année,
plusieurs millions d'analyses. Croisé avec les populations communales de l'INSEE.
Périmètre : **France entière, 2023 à 2025**.

## Architecture

Python prépare les données en local (couches raw → staging → marts en Parquet), BigQuery stocke le modèle final
et sert au contrôle en SQL, Power BI restitue. Le modèle est une **constellation** : une table de faits par prélèvement,
une table de faits par analyse d'un paramètre soumis à une limite sanitaire, et des dimensions partagées
(date, réseau, commune, paramètre). Détails et schémas : [`docs/technique/architecture.md`](docs/technique/architecture.md).

![Projet BigQuery et dataset du projet](docs/images/phase3-bigquery-dataset.png)

## Stack prévue

`Python` · `Parquet` · `BigQuery` · `SQL` · `Power BI` · `Git`

Le traitement lourd est fait en local en Python : le BigQuery gratuit (Sandbox) est limité à 10 GiB de stockage à vie,
il ne reçoit donc que les tables finales.

## Organisation du dossier

```
07-qualite-eau-potable/
├── README.md
├── docs/
│   ├── 00-etude-marche.md        ← phase 0
│   ├── 01-audit-donnees.md       ← phase 1 (décision GO)
│   ├── 05-resultats-analyse.md   ← phase 5 (5 hypothèses)
│   ├── phase0/                   ← offres analysées et fréquences des compétences
│   ├── fonctionnel/              ← cadrage, KPI, backlog, maquette, recette
│   ├── technique/                ← architecture, modèle de données
│   ├── images/                   ← captures d'écran
│   └── journal-technique.md      ← problèmes rencontrés et solutions
├── src/                          ← code Python (téléchargement → tests → chargement) et vues SQL (src/sql/)
├── analyses/                     ← requêtes SQL de l'analyse (une par hypothèse)
├── dashboard/                    ← tableau de bord
└── .gitignore
```

## Reproduire

Prérequis : Python 3.12, `pandas` et `pyarrow` (`python -m pip install pandas pyarrow`), le fichier INSEE
[populations de référence](https://www.insee.fr/fr/statistiques/8680726) (`donnees_communes.csv`) dans `data-eau/ref/insee/`.
Les données sont rangées hors du dépôt, dans `~/Dev/data-eau` (modifiable avec la variable d'environnement `DATA_EAU`).

```
python src/03_telecharger.py      # télécharge et vérifie 2023-2025 (~870 Mo)
python src/04_staging.py          # CSV -> Parquet nettoyé
python src/05_marts.py            # modèle en constellation
python src/06_tests_qualite.py    # tests de qualité (code retour 1 en cas d'échec)
python src/07_charger_bigquery.py # chargement dans BigQuery (gcloud auth application-default login au préalable)
python src/08_creer_vues.py       # vues SQL des indicateurs + contrôle SQL / Python
```

Le projet GCP et le dataset se règlent dans `src/config.py` (`GCP_PROJET`, `BQ_DATASET`). En mode Sandbox, tables et vues expirent après 60 jours : relancer les deux dernières commandes suffit.

![Tests de qualité au vert](docs/images/phase4-tests-qualite.png)

![Tables chargées dans BigQuery](docs/images/phase4-bigquery-tables.png)
