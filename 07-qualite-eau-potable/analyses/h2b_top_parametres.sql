-- H2 (suite) : quels paramètres dépassent le plus souvent leur limite ? (2023-2025, France entière)
SELECT
  p.libelle,
  p.famille,
  COUNT(DISTINCT d.reference_prel) AS prelevements_en_depassement,
  COUNT(DISTINCT d.cd_reseau)      AS reseaux_concernes,
  ROUND(MAX(d.limite_max), 3)      AS limite,
  ANY_VALUE(d.unite)               AS unite
FROM `p07-qualite-eau.eau_marts.fait_depassement` AS d
JOIN `p07-qualite-eau.eau_marts.dim_parametre` AS p USING (cd_parametre)
GROUP BY p.libelle, p.famille
ORDER BY prelevements_en_depassement DESC
LIMIT 15;
