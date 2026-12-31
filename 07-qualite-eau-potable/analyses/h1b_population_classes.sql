-- H1 (suite) : combien d'habitants vivent dans chaque classe de taille de réseau,
-- et combien sont desservis par un réseau ayant eu au moins une non-conformité bactériologique (2023-2025) ?
-- Sert à chiffrer l'impact de la recommandation : le taux dit « où le risque est fort »,
-- la population dit « combien de personnes sont concernées ».
WITH reseaux AS (
  SELECT
    r.cd_reseau,
    r.population_desservie,
    CASE
      WHEN r.population_desservie < 500    THEN '1. Moins de 500 hab.'
      WHEN r.population_desservie <= 10000 THEN '2. De 500 à 10 000 hab.'
      ELSE                                      '3. Plus de 10 000 hab.'
    END AS classe_taille,
    COUNTIF(p.nc_bacterio_limite) AS nb_nc_bacterio
  FROM `p07-qualite-eau.eau_marts.dim_reseau` AS r
  LEFT JOIN `p07-qualite-eau.eau_marts.fait_prelevement` AS p USING (cd_reseau)
  WHERE r.population_desservie > 0
  GROUP BY r.cd_reseau, r.population_desservie, classe_taille
)
SELECT
  classe_taille,
  COUNT(*)                                                              AS nb_reseaux,
  ROUND(SUM(population_desservie))                                      AS population,
  ROUND(100 * SUM(population_desservie) / SUM(SUM(population_desservie)) OVER (), 1) AS part_population_pct,
  COUNTIF(nb_nc_bacterio > 0)                                           AS reseaux_avec_nc_bacterio,
  ROUND(100 * COUNTIF(nb_nc_bacterio > 0) / COUNT(*), 1)                AS part_reseaux_avec_nc_pct,
  ROUND(SUM(IF(nb_nc_bacterio > 0, population_desservie, 0)))           AS population_concernee
FROM reseaux
GROUP BY classe_taille
ORDER BY classe_taille;
