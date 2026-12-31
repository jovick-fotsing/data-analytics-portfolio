-- H2 : les bactéries (microbiologie) et les pesticides représentent au moins 50 % des dépassements
--      de limites de qualité (2023-2025, France entière).
-- Deux unités de compte, car un même prélèvement peut dépasser sur plusieurs paramètres :
--   1. les ANALYSES en dépassement (un prélèvement avec 3 pesticides en excès compte 3 fois) ;
--   2. les PRÉLÈVEMENTS concernés (un prélèvement compte une fois par famille).
-- Un prélèvement rattaché à plusieurs réseaux compte une seule fois (DISTINCT sans le réseau).
WITH dep AS (
  SELECT DISTINCT d.reference_prel, d.cd_parametre, p.famille
  FROM `p07-qualite-eau.eau_marts.fait_depassement` AS d
  JOIN `p07-qualite-eau.eau_marts.dim_parametre` AS p USING (cd_parametre)
),
total AS (
  SELECT COUNT(*) AS nb_analyses, COUNT(DISTINCT reference_prel) AS nb_prelevements FROM dep
),
par_famille AS (
  SELECT famille, COUNT(*) AS analyses, COUNT(DISTINCT reference_prel) AS prelevements
  FROM dep
  GROUP BY famille
)
SELECT
  famille,
  analyses                                            AS analyses_en_depassement,
  ROUND(100 * analyses / total.nb_analyses, 1)        AS part_analyses_pct,
  prelevements                                        AS prelevements_concernes,
  ROUND(100 * prelevements / total.nb_prelevements, 1) AS part_prelevements_pct
FROM par_famille, total

UNION ALL

-- Ligne de synthèse pour H2 : prélèvements avec au moins un dépassement bactérien OU pesticide
SELECT
  '= Bactéries OU pesticides (H2)',
  NULL, NULL,
  COUNT(DISTINCT reference_prel),
  ROUND(100 * COUNT(DISTINCT reference_prel) / ANY_VALUE(total.nb_prelevements), 1)
FROM dep, total
WHERE famille IN ('Microbiologie', 'Pesticides')

ORDER BY prelevements_concernes DESC;
