-- H4 (2/2) : le taux bactériologique de l'été (juin à septembre) est-il au moins 1,5 fois celui de l'hiver
--            (décembre à mars) ? Par année, sur 3 ans, et séparément petits réseaux / autres réseaux
--            (pour vérifier que l'effet n'est pas seulement un changement du mélange de réseaux contrôlés).
WITH petits AS (
  SELECT cd_reseau, population_desservie > 0 AND population_desservie < 500 AS petit
  FROM `p07-qualite-eau.eau_marts.dim_reseau`
),
prelevements AS (
  SELECT
    p.reference_prel,
    DIV(p.date_key, 10000)               AS annee,
    MOD(DIV(p.date_key, 100), 100)       AS mois,
    LOGICAL_OR(IFNULL(r.petit, FALSE))   AS petit_reseau,
    ANY_VALUE(p.mesure_bacterio)         AS mesure_bacterio,
    ANY_VALUE(p.nc_bacterio_limite)      AS nc_bacterio
  FROM `p07-qualite-eau.eau_marts.fait_prelevement` AS p
  LEFT JOIN petits AS r USING (cd_reseau)
  GROUP BY p.reference_prel, annee, mois
),
saisons AS (
  SELECT *,
    CASE WHEN mois BETWEEN 6 AND 9 THEN 'ete' WHEN mois IN (12, 1, 2, 3) THEN 'hiver' END AS saison
  FROM prelevements
),
groupes AS (
  SELECT CAST(annee AS STRING) AS periode, 'Tous les réseaux' AS perimetre, * FROM saisons
  UNION ALL SELECT '2023-2025', 'Tous les réseaux', * FROM saisons
  UNION ALL SELECT '2023-2025', 'Petits réseaux (< 500 hab.)', * FROM saisons WHERE petit_reseau
  UNION ALL SELECT '2023-2025', 'Autres réseaux', * FROM saisons WHERE NOT petit_reseau
),
taux AS (
  SELECT
    periode, perimetre,
    SAFE_DIVIDE(COUNTIF(saison = 'ete' AND nc_bacterio),     COUNTIF(saison = 'ete' AND mesure_bacterio))     AS taux_ete,
    SAFE_DIVIDE(COUNTIF(saison = 'hiver' AND nc_bacterio),   COUNTIF(saison = 'hiver' AND mesure_bacterio))   AS taux_hiver,
    COUNTIF(saison = 'ete' AND mesure_bacterio)   AS nb_ete,
    COUNTIF(saison = 'hiver' AND mesure_bacterio) AS nb_hiver
  FROM groupes
  GROUP BY periode, perimetre
)
SELECT
  perimetre, periode, nb_ete, nb_hiver,
  ROUND(100 * taux_ete, 2)   AS taux_ete_pct,
  ROUND(100 * taux_hiver, 2) AS taux_hiver_pct,
  ROUND(SAFE_DIVIDE(taux_ete, taux_hiver), 2) AS rapport_ete_hiver
FROM taux
ORDER BY perimetre DESC, periode;
