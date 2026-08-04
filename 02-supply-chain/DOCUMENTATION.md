# Documentation — Tableau de bord Performance Supply Chain

> Document de reprise : tout ce qu'il faut savoir pour comprendre, vérifier ou reprendre ce projet.
> Auteur : Jovick Fotsing · Outils : SQL (SQLite / DB Browser), Power Query, DAX, Power BI.

---

## 1. Objectif

Analyser la performance **commerciale** (ventes, marge) et **logistique** (délais, retards) d'un distributeur, à partir d'un jeu de données transactionnel, et identifier les leviers de pilotage (ex. modes d'expédition défaillants).

## 2. Source des données

| Élément | Détail |
|---|---|
| Jeu de données | DataCo Smart Supply Chain (Kaggle) |
| Fichier brut | `DataCoSupplyChainDataset.csv` — 180 519 lignes, 53 colonnes |
| Période | 01/01/2015 → 31/01/2018 |
| Encodage d'origine | Latin-1 (accents à corriger à l'import) |
| Fichier ignoré | `tokenized_access_logs.csv` (journal web, hors périmètre) |

## 3. Pipeline (chaîne de traitement)

```
CSV brut → SQLite (normalisation + requêtes SQL) → export CSV → Power Query (nettoyage) → Power BI (modèle + DAX + dashboard)
```

1. **SQL (`analyse_supply_chain.sql`)** : le fichier plat est éclaté en 3 tables reliées via `CREATE TABLE AS SELECT DISTINCT`, puis interrogé (jointures, agrégations).
2. **Export** des 3 tables en CSV (UTF-8).
3. **Power Query** : correction de l'encodage, des dates (format US M/J/AAAA) et des décimales (point → paramètres régionaux anglais).
4. **Power BI** : modèle en étoile (relations), mesures DAX, dashboard.

## 4. Modèle de données (schéma en étoile)

- **Fact_Orders** (faits) — 1 ligne = 1 ligne de commande.
- **Dim_Customer** (dimension) — 1 ligne = 1 client (20 652).
- **Dim_Product** (dimension) — 1 ligne = 1 produit (118).
- Relations : `Dim_Customer[customer_id] 1→* Fact_Orders`, `Dim_Product[product_id] 1→* Fact_Orders`.

## 5. Dictionnaire de données

### Table `Fact_Orders`

| Colonne | Description | Type |
|---|---|---|
| order_item_id | Identifiant unique de la ligne de commande (clé) | Entier |
| order_id | Identifiant de la commande (plusieurs lignes possibles) | Entier |
| customer_id | Clé étrangère vers Dim_Customer | Entier |
| product_id | Clé étrangère vers Dim_Product | Entier |
| date_commande | Date de la commande | Date/Heure |
| date_expedition | Date d'expédition | Date/Heure |
| ventes | Montant des ventes de la ligne | Décimal |
| quantite | Quantité commandée | Entier |
| profit | Profit de la commande | Décimal |
| remise | Remise appliquée | Décimal |
| jours_reels | Jours d'expédition réels | Entier |
| jours_prevus | Jours d'expédition planifiés | Entier |
| risque_retard | Indicateur de retard (1 = en retard, 0 = à l'heure) | Entier |
| statut_livraison | Statut : Advance / Late delivery / On time / Canceled | Texte |
| mode_expedition | First / Second / Same Day / Standard Class | Texte |
| statut_commande | COMPLETE, PENDING, CANCELED… | Texte |
| marche | Marché de livraison (Europe, LATAM, USCA…) | Texte |
| region | Région de livraison | Texte |

### Table `Dim_Customer`

| Colonne | Description | Type |
|---|---|---|
| customer_id | Identifiant unique du client (clé) | Entier |
| prenom / nom | Nom du client | Texte |
| segment | Consumer / Corporate / Home Office | Texte |
| ville / etat / pays | Localisation du client | Texte |

### Table `Dim_Product`

| Colonne | Description | Type |
|---|---|---|
| product_id | Identifiant unique du produit (clé) | Entier |
| produit | Nom du produit | Texte |
| categorie | Catégorie de produit | Texte |
| departement | Rayon / département | Texte |
| prix | Prix unitaire | Décimal |

## 6. Mesures DAX

| Mesure | Formule (résumé) |
|---|---|
| Ventes totales | `SUM(ventes)` |
| Profit total | `SUM(profit)` |
| Marge % | `DIVIDE([Profit total],[Ventes totales])` |
| Taux de retard | `AVERAGE(risque_retard)` |
| Délai moyen réel | `AVERAGE(jours_reels)` |
| Délai moyen prévu | `AVERAGE(jours_prevus)` |
| Écart de délai | `[Délai moyen réel] - [Délai moyen prévu]` |
| Nombre de commandes | `DISTINCTCOUNT(order_id)` |

## 7. Chiffres de contrôle (toutes années, sans filtre)

| Indicateur | Valeur attendue |
|---|---|
| Ventes totales | 36 784 735 |
| Profit total | 3 966 903 |
| Marge % | 10,8 % |
| Taux de retard | 54,8 % |
| Délai moyen réel / prévu | 3,50 j / 2,93 j |
| Nombre de commandes | 65 752 |

## 8. Décisions et limites connues

- **Coût aidé non applicable** : ce jeu contient ventes et profit directs (pas besoin d'un référentiel de coûts).
- **2018 exclu des tendances** : janvier uniquement (2 123 lignes).
- **2017 : couverture partielle à partir d'octobre** — le volume chute d'environ 60 % (oct.–déc.). Le repli de fin 2017 est donc en partie un effet de couverture, pas seulement une baisse d'activité. Années pleinement régulières : 2015 et 2016.
- **Correspondance déchet/coût** : sans objet (données financières fournies directement).

## 9. Fichiers du projet

| Fichier | Rôle |
|---|---|
| `DataCoSupplyChainDataset.csv` | Données brutes |
| `supplychain.db` | Base SQLite (tables normalisées) |
| `analyse_supply_chain.sql` | Script SQL (modélisation + analyses) |
| `Dim_Customer.csv`, `Dim_Product.csv`, `Fact_Orders.csv` | Tables exportées pour Power BI |
| `*.pbix` | Rapport Power BI |
| `Performance_Supply_Chain_Note_de_projet.docx` | Note de projet |
| `DOCUMENTATION.md` | Ce document |
