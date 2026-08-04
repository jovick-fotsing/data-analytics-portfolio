# 🛡️ Pilotage assurance — Sinistralité & Objectifs

> Tableau de bord d'un **assureur pan-européen** (7 pays, 2019–2024), intégrant **CSV + PostgreSQL + API REST**.

**Page Synthèse — sinistralité**
![Page Synthèse](./images/synthese.png)

**Page Primes & Objectifs — commercial**
![Page Primes et Objectifs](./images/synthese2.png)

## 🎯 Objectif & problématique

Croiser la **rentabilité technique** (ratio Sinistres/Primes, le **S/P**) et la **performance commerciale** (primes vs objectifs), par pays, agence, produit et dans le temps. *Où l'assureur gagne-t-il ou perd-il de l'argent, et pourquoi ?*

## 🔌 Architecture multi-sources (le point fort)

Trois types de sources dans **un seul modèle** :

- 🗂️ **CSV** — dimensions, contrats, objectifs (Power Query)
- 🐘 **PostgreSQL** — table `fact_sinistres` chargée en base puis connectée en natif ([`charger_fact_sinistres.sql`](./charger_fact_sinistres.sql))
- 🌍 **API REST** — population par pays via l'**API Banque Mondiale** (`Web.Contents` + parsing JSON en M)

## 🏗️ Modèle & DAX

- Modèle en **étoile à 2 tables de faits** (`Fact_Polices`, `Fact_sinistres`) partageant les dimensions
- **Time Intelligence** (`DATEADD` — évolution N-1)
- **Relation virtuelle TREATAS** (primes réelles vs objectifs, table déconnectée)
- **Sécurité RLS** par pays (un manager ne voit que sa zone)

## 🎨 Restitution

Rapport **2 pages** · carte **choroplèthe** du S/P · **drill-through** (pays → agences) · **tooltips personnalisés** · **bookmarks** · thème corporate ([`Theme_Assurance_Corporate.json`](./Theme_Assurance_Corporate.json)).

## 📈 Résultats

- Ratio S/P global **61,8 %** (sain)
- Produit **Habitation déficitaire** (S/P **153 %**) — petit en primes (7 %), lourd en sinistres
- **Allemagne** la plus sinistrée ; objectifs de primes atteints à **99,9 %**

## ⚠️ Transparence

> Données **simulées** de façon réaliste (S/P calibré à ~62 %), à des fins de démonstration méthodologique. Population = instantané 2023. Voir [`DOCUMENTATION.md`](./DOCUMENTATION.md).

## 🛠️ Stack

`PostgreSQL` · `API REST` · `Power Query (M)` · `DAX` · `Power BI`
