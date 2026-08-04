/* =====================================================================
   Projet : Tableau de bord de performance supply chain
   Source : DataCo Smart Supply Chain  (180 519 lignes de commande)
   Outil  : SQLite  (DB Browser for SQLite)
   Auteur : Jovick Fotsing
   Objet  : normaliser le fichier plat en modele en etoile, puis analyser
   ===================================================================== */


/* =====================================================================
   1. MODELISATION - eclater le fichier plat en tables reliees
   ===================================================================== */

-- Dimension Clients : une seule ligne par client (20 652 clients)
CREATE TABLE Dim_Customer AS
SELECT DISTINCT
    "Customer Id"      AS customer_id,
    "Customer Fname"   AS prenom,
    "Customer Lname"   AS nom,
    "Customer Segment" AS segment,
    "Customer City"    AS ville,
    "Customer State"   AS etat,
    "Customer Country" AS pays
FROM raw_supplychain;

-- Dimension Produits : une seule ligne par produit (118 produits)
CREATE TABLE Dim_Product AS
SELECT DISTINCT
    "Product Card Id"  AS product_id,
    "Product Name"     AS produit,
    "Category Name"    AS categorie,
    "Department Name"  AS departement,
    CAST("Product Price" AS REAL) AS prix
FROM raw_supplychain;

-- Table de faits : une ligne par ligne de commande (180 519 lignes)
CREATE TABLE Fact_Orders AS
SELECT
    "Order Item Id"                       AS order_item_id,
    "Order Id"                            AS order_id,
    "Customer Id"                         AS customer_id,
    "Product Card Id"                     AS product_id,
    "order date (DateOrders)"             AS date_commande,
    "shipping date (DateOrders)"          AS date_expedition,
    CAST("Sales" AS REAL)                 AS ventes,
    CAST("Order Item Quantity" AS INTEGER) AS quantite,
    CAST("Order Profit Per Order" AS REAL) AS profit,
    CAST("Order Item Discount" AS REAL)   AS remise,
    CAST("Days for shipping (real)" AS INTEGER)      AS jours_reels,
    CAST("Days for shipment (scheduled)" AS INTEGER) AS jours_prevus,
    CAST("Late_delivery_risk" AS INTEGER) AS risque_retard,
    "Delivery Status"                     AS statut_livraison,
    "Shipping Mode"                       AS mode_expedition,
    "Order Status"                        AS statut_commande,
    "Market"                              AS marche,
    "Order Region"                        AS region
FROM raw_supplychain;


/* =====================================================================
   2. ANALYSES
   ===================================================================== */

-- A. KPI globaux
--    Attendu : 36 784 735 ventes | 3 966 903 profit | 54,8 % retard | 3,5 j
SELECT
    ROUND(SUM(ventes))              AS ventes_totales,
    ROUND(SUM(profit))              AS profit_total,
    ROUND(AVG(risque_retard)*100,1) AS taux_retard_pct,
    ROUND(AVG(jours_reels),1)       AS delai_moyen_jours
FROM Fact_Orders;

-- B. Taux de retard par mode d'expedition
--    Insight : First Class livre en retard dans 95,3 % des cas
SELECT
    mode_expedition,
    COUNT(*)                        AS nb_lignes,
    ROUND(AVG(risque_retard)*100,1) AS taux_retard_pct
FROM Fact_Orders
GROUP BY mode_expedition
ORDER BY taux_retard_pct DESC;

-- C. Top 10 categories par profit  (jointure fait x dimension produit)
SELECT
    p.categorie,
    ROUND(SUM(f.ventes)) AS ventes,
    ROUND(SUM(f.profit)) AS profit
FROM Fact_Orders f
JOIN Dim_Product p ON f.product_id = p.product_id
GROUP BY p.categorie
ORDER BY profit DESC
LIMIT 10;

-- D. Retard et profit par marche
SELECT
    marche,
    ROUND(AVG(risque_retard)*100,1) AS taux_retard_pct,
    ROUND(SUM(profit))              AS profit
FROM Fact_Orders
GROUP BY marche
ORDER BY profit DESC;

-- E. Segments de clients les plus rentables  (jointure fait x dimension client)
SELECT
    c.segment,
    COUNT(DISTINCT f.order_id) AS nb_commandes,
    ROUND(SUM(f.profit))       AS profit
FROM Fact_Orders f
JOIN Dim_Customer c ON f.customer_id = c.customer_id
GROUP BY c.segment
ORDER BY profit DESC;
