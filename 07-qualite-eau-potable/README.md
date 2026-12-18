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
| 2 — Cadrage fonctionnel | ⏳ À venir | `docs/fonctionnel/` |
| 3 — Conception technique | ⏳ À venir | `docs/technique/` |
| 4 — Ingestion et préparation | ⏳ À venir | `src/` |
| 5 — Analyse | ⏳ À venir | `docs/05-resultats-analyse.md` |
| 6 — Modélisation avancée | ⏳ Si pertinent | |
| 7 — Restitution | ⏳ À venir | `dashboard/` |

## Pourquoi ce sujet

Le sujet a été choisi à partir de l'analyse de **103 offres récentes** (Data Analyst et Product Owner Data, France) :
il fait travailler les compétences les plus demandées (Python, qualité des données, gouvernance, statistiques,
BigQuery, Git) sur les données officielles du contrôle sanitaire de l'eau (plusieurs millions d'analyses par an).
Détails : [`docs/00-etude-marche.md`](docs/00-etude-marche.md).

## Données

Contrôle sanitaire de l'eau du robinet (ministère chargé de la Santé, Licence Ouverte 2.0) : environ 2 Go par année,
plusieurs millions d'analyses. Croisé avec les populations communales de l'INSEE.
Périmètre : **France entière, 2023 à 2025**.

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
│   ├── phase0/                   ← offres analysées et fréquences des compétences
│   ├── fonctionnel/              ← cadrage, KPI, backlog, maquette, recette
│   ├── technique/                ← architecture, modèle de données
│   ├── images/                   ← captures d'écran
│   └── journal-technique.md      ← problèmes rencontrés et solutions
├── src/                          ← code Python et SQL (01_audit_echantillon.py, 02_test_jointures.py)
├── dashboard/                    ← tableau de bord
└── .gitignore
```
