# Documentation — Pilotage de la performance et de la sinistralité (assureur pan-européen)

> Document de reprise : tout ce qu'il faut pour comprendre, vérifier ou reprendre ce projet Power BI.
> Auteur : Jovick Fotsing · Outils : Power BI, Power Query (M), DAX, PostgreSQL, API REST.

---

## 1. Objectif & problématique

**Objectif :** doter la direction d'un assureur d'un tableau de bord unique croisant la performance **commerciale** (primes, objectifs) et la **rentabilité technique** (sinistralité), par pays, agence, produit et dans le temps.

**Problématique :** *où l'assureur gagne-t-il ou perd-il de l'argent, et pourquoi ?* — quels pays/produits dégradent la rentabilité, les objectifs de primes sont-ils atteints, comment évolue la sinistralité.

**Indicateur central :** le **ratio Sinistres / Primes (S/P)** — sous ~100 % l'activité est rentable, au-dessus elle perd de l'argent.

## 2. Nature des données

> **Données simulées** de façon réaliste, à des fins de démonstration (ratio S/P calibré à ~62 %, cohérent avec le marché). Assureur fictif opérant dans **7 pays européens** (France, Belgique, Espagne, Italie, Allemagne, Portugal, Pays-Bas), période **2019-2024**.

| Table | Contenu | Volume |
|---|---|---|
| Fact_Polices | Contrats (primes) | 13 000 |
| Fact_sinistres | Sinistres (montants, types) | 6 407 |
| Dim_Client | Clients (segment, région) | 5 000 |
| Dim_Agence | Agences (pays, région, manager) | 20 |
| Dim_Produit | Produits (Auto, Santé, Vie…) | 15 |
| Ref_Objectifs | Objectifs de primes par pays/an | 42 |

## 3. Architecture multi-sources (intégration)

Le projet démontre l'intégration de **trois types de sources** dans un même modèle :

1. **Fichiers CSV** — dimensions, polices, objectifs (Power Query).
2. **Base de données PostgreSQL** — la table `fact_sinistres` a été chargée dans PostgreSQL (via script SQL) puis connectée nativement à Power BI (connecteur PostgreSQL).
3. **API REST** — la population par pays est récupérée en direct via l'**API de la Banque Mondiale** (`Web.Contents` + parsing JSON en M), instantané 2023.

## 4. Modèle de données (étoile, 2 faits partagés)

- **Faits :** `Fact_Polices`, `Fact_sinistres`
- **Dimensions partagées :** `Dim_Client`, `Dim_Agence`, `Dim_Produit`
- **`Dim_Date`** (table DAX `CALENDAR`) — reliée à `date_souscription` (polices) ET `date_sinistre` (sinistres)
- **`Pays_API`** — population par pays (bidirectionnel avec `Dim_Agence` pour réagir au filtre)
- **`Ref_Objectifs`** — table **déconnectée** (utilisée via TREATAS)

Points de vigilance résolus : suppression d'un snowflake `Dim_Client → Dim_Agence` (ambiguïté), activation des relations `Dim_Date → Fact_Polices`, sens de filtre pour la population.

## 5. Mesures DAX

| Mesure | Logique |
|---|---|
| Primes totales | `SUM(Fact_Polices[prime_annuelle])` |
| Sinistres remboursés | `SUM(Fact_sinistres[montant_rembourse])` |
| Ratio S/P | `DIVIDE([Sinistres remboursés],[Primes totales])` |
| Nombre de polices / sinistres | `COUNTROWS(...)` |
| Primes N-1 | `CALCULATE([Primes totales], DATEADD(Dim_Date[Date],-1,YEAR))` — **Time Intelligence** |
| Évolution primes % | `DIVIDE([Primes totales]-[Primes N-1],[Primes N-1])` (avec `VAR`) |
| Objectif primes | `CALCULATE(SUM(Ref_Objectifs[objectif_primes]), TREATAS(...))` — **relation virtuelle** |
| Taux d'atteinte | `DIVIDE([Primes totales],[Objectif primes])` |
| Population | `SUM(Pays_API[population])` |

## 6. Restitution (2 pages + interactions)

- **Page « Synthèse » (sinistralité)** : KPI, carte choroplèthe du S/P par pays, S/P par produit, évolution du S/P par an.
- **Page « Primes & Objectifs » (commercial)** : KPI d'atteinte, primes vs objectif par pays (TREATAS), évolution N-1, matrice d'atteinte, répartitions produit/statut/segment.
- **Interactions avancées** : drill-through (pays → détail agences), **tooltip personnalisé** (mini-dashboard au survol), **bookmark** (bouton réinitialiser).
- **Thème** corporate bleu marine / teal.

## 7. Sécurité (RLS)

Rôle **`Manager France`** (et déclinable par pays) : filtre `Dim_Agence[pays] = "France"`. Un manager ne voit que sa zone. Testé via « Afficher en tant que ». *Piste senior : RLS dynamique via `USERPRINCIPALNAME()` + table de correspondance.*

## 8. Chiffres de contrôle (sans filtre)

| Indicateur | Valeur |
|---|---|
| Primes totales | 9 594 835 € |
| Sinistres remboursés | 5 933 129 € |
| Ratio S/P | 61,8 % |
| Taux d'atteinte des objectifs | 99,9 % |
| Polices / Sinistres | 13 000 / 6 407 |

## 9. Enseignements clés

- **Habitation : S/P de 153 %** — produit déficitaire (petit en primes, 7 %, mais lourd en sinistres).
- **Allemagne : S/P le plus élevé (66,6 %)** ; sinistralité globalement homogène (~60 %).
- Objectifs de primes globalement atteints (99,9 %), avec des écarts par pays.

## 10. Limites assumées

- Données **simulées** (démonstration méthodologique).
- **Population sur un seul millésime (2023)** → ne réagit pas au filtre année (volontaire).
- Sources locales → actualisation planifiée nécessiterait une **passerelle (Gateway)**.

## 11. Compétences démontrées

Intégration multi-sources (CSV, **SQL / PostgreSQL**, **API REST**) · modélisation en étoile à deux faits · **DAX avancé** (Time Intelligence `DATEADD`, **TREATAS**, variables) · cartes choroplèthes · **drill-through, bookmarks, tooltips personnalisés** · **RLS** · publication · rigueur et documentation.

## 12. Fichiers du projet

| Fichier | Rôle |
|---|---|
| `*.csv` (6) | Données simulées |
| `charger_fact_sinistres.sql` | Script de chargement PostgreSQL |
| `Assurance.pbix` | Rapport Power BI |
| `Theme_Assurance_Corporate.json` | Thème visuel |
| `DOCUMENTATION.md` | Ce document |
