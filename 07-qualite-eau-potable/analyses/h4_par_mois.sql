-- H4 (1/2) : taux de non-conformité bactériologique par mois de l'année (2023-2025 cumulés, France).
-- Colonne de contrôle : part des prélèvements faits sur des petits réseaux (< 500 hab.), pour repérer
-- un éventuel changement du « mélange » de réseaux contrôlés selon la saison.
WITH petits AS (
  SELECT cd_reseau, population_desservie > 0 AND population_desservie < 500 AS petit
  FROM `p07-qualite-eau.eau_marts.dim_reseau`
),
prelevements AS (
  SELECT
    p.reference_prel,
    MOD(DIV(p.date_key, 100), 100)       AS mois,
    LOGICAL_OR(IFNULL(r.petit, FALSE))   AS petit_reseau,
    ANY_VALUE(p.mesure_bacterio)         AS mesure_bacterio,
    ANY_VALUE(p.nc_bacterio_limite)      AS nc_bacterio
  FROM `p07-qualite-eau.eau_marts.fait_prelevement` AS p
  LEFT JOIN petits AS r USING (cd_reseau)
  GROUP BY p.reference_prel, mois
)
SELECT
  mois,
  COUNTIF(mesure_bacterio) AS nb_prelevements_bacterio,
  COUNTIF(nc_bacterio)     AS nb_non_conformes,
  ROUND(100 * SAFE_DIVIDE(COUNTIF(nc_bacterio), COUNTIF(mesure_bacterio)), 2) AS taux_pct,
  ROUND(100 * SAFE_DIVIDE(COUNTIF(mesure_bacterio AND petit_reseau), COUNTIF(mesure_bacterio)), 1) AS part_petits_reseaux_pct
FROM prelevements
GROUP BY mois
ORDER BY mois;
