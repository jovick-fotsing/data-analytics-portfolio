-- Contrôle « par deux chemins » des mesures DAX de la page 1 (tests R08 et R11), portefeuille, 2023-2025.
-- K7 : habitants des communes DISTINCTES desservies par au moins un réseau du portefeuille
--      ayant eu au moins un dépassement de limite sanitaire.
-- K8 : K7 ÷ habitants des communes desservies par les réseaux du portefeuille.
-- K13 : réseaux du portefeuille en alerte sanitaire (au moins 3 mois avec dépassement).
WITH reseaux_portefeuille AS (
  SELECT cd_reseau FROM `p07-qualite-eau.eau_marts.dim_reseau` WHERE dans_portefeuille
),
reseaux_nc AS (
  SELECT DISTINCT p.cd_reseau
  FROM `p07-qualite-eau.eau_marts.fait_prelevement` AS p
  JOIN reseaux_portefeuille USING (cd_reseau)
  WHERE p.nc_sanitaire
),
communes_exposees AS (
  SELECT DISTINCT code_insee FROM `p07-qualite-eau.eau_marts.pont_reseau_commune`
  WHERE cd_reseau IN (SELECT cd_reseau FROM reseaux_nc)
),
communes_desservies AS (
  SELECT DISTINCT code_insee FROM `p07-qualite-eau.eau_marts.pont_reseau_commune`
  WHERE cd_reseau IN (SELECT cd_reseau FROM reseaux_portefeuille)
),
k7 AS (
  SELECT SUM(population) AS habitants_exposes
  FROM `p07-qualite-eau.eau_marts.dim_commune`
  WHERE code_insee IN (SELECT code_insee FROM communes_exposees)
),
population AS (
  SELECT SUM(population) AS population_perimetre
  FROM `p07-qualite-eau.eau_marts.dim_commune`
  WHERE code_insee IN (SELECT code_insee FROM communes_desservies)
),
k13 AS (
  SELECT COUNTIF(alerte_sanitaire) AS reseaux_en_alerte
  FROM `p07-qualite-eau.eau_marts.v_indicateurs_reseau`
  WHERE dans_portefeuille
)
SELECT
  k7.habitants_exposes AS k7_habitants_exposes,
  population.population_perimetre,
  ROUND(100 * k7.habitants_exposes / population.population_perimetre, 2) AS k8_part_exposee_pct,
  k13.reseaux_en_alerte AS k13_reseaux_en_alerte
FROM k7 CROSS JOIN population CROSS JOIN k13;
