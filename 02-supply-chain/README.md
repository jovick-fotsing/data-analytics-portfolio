# 🚚 Performance Supply Chain — SQL + Power BI

> Analyse des **opérations et de la logistique** d'un distributeur · 180 000 lignes de commande, 2015–2018.

![Dashboard](./images/dashboard.png)
<!-- Ajoute ta capture dans images/ (dashboard.png) -->

## 🎯 Objectif

Relier la performance **commerciale** (ventes, marge) et **logistique** (délais, retards) pour répondre à une question de pilotage : *où perd-on du temps et de la marge ?*

## 📊 Données

**DataCo Smart Supply Chain** — 180 519 lignes de commande, 53 colonnes, 5 marchés mondiaux (Europe, LATAM, Pacifique-Asie, USCA, Afrique).

## 🔧 Démarche

1. Chargement du fichier plat dans une base **SQL (SQLite)**
2. **Normalisation** en modèle en étoile via `CREATE TABLE AS SELECT DISTINCT` → `Fact_Orders` + `Dim_Customer` + `Dim_Product`
3. **Requêtes analytiques** (jointures, agrégations, `GROUP BY`) — voir [`analyse_supply_chain.sql`](./analyse_supply_chain.sql)
4. Préparation Power Query, **mesures DAX**, dashboard interactif

## ⚠️ Défis techniques relevés

- Encodage **Latin-1**, dates au **format américain**, décimales **à point** (formats internationaux)
- Détection d'une **couverture de données partielle** faussant les tendances → exclue et documentée
- Choix du bon graphique : *un taux n'est pas une part d'un tout* (anneau → barres)

## 📈 Résultats & insights

- **54,8 % de retards** — problème structurel (tous les marchés ~55 %)
- Le mode **« First Class » livré en retard dans 95 % des cas** (le plus cher, le moins fiable)
- Livraisons **0,57 jour** au-delà du délai prévu · marge globale **10,8 %**
- Dictionnaire de données et documentation de reprise produits

## 🛠️ Stack

`SQL (SQLite)` · `Power Query (M)` · `DAX` · `Power BI`

## 📂 Contenu

- [`analyse_supply_chain.sql`](./analyse_supply_chain.sql) — modélisation + requêtes d'analyse
