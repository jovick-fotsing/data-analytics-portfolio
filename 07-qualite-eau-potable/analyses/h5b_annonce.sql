-- H5 bis : les voyants orange ANNONCENT-ils les voyants rouges ?
-- La requête h5 compare références et limites sur la même période : elle montre un lien,
-- pas une annonce. Ici, on sépare le temps :
--   - les groupes sont faits avec les références de 2023 uniquement ;
--   - on mesure ensuite le taux de dépassement des limites en 2024-2025.
-- Si le groupe « au-dessus de la médiane en 2023 » dépasse plus souvent les limites ensuite,
-- les références peuvent servir de signal d'alerte précoce.
-- Réseaux retenus : au moins 4 prélèvements avec une référence mesurée en 2023
-- et au moins 8 prélèvements avec une mesure sanitaire en 2024-2025.
WITH ref_2023 AS (
  SELECT
    p.cd_reseau,
    CASE
      WHEN r.population_desservie < 500    THEN '1. Moins de 500 hab.'
      WHEN r.population_desservie <= 10000 THEN '2. De 500 à 10 000 hab.'
      ELSE                                      '3. Plus de 10 000 hab.'
    END AS classe_taille,
    SAFE_DIVIDE(COUNTIF(p.nc_fonctionnement), COUNTIF(p.mesure_fonctionnement)) AS taux_ref_2023
  FROM `p07-qualite-eau.eau_marts.fait_prelevement` AS p
  JOIN `p07-qualite-eau.eau_marts.dim_reseau` AS r USING (cd_reseau)
  WHERE DIV(p.date_key, 10000) = 2023 AND r.population_desservie > 0
  GROUP BY p.cd_reseau, classe_taille
  HAVING COUNTIF(p.mesure_fonctionnement) >= 4
),
suite AS (
  SELECT cd_reseau
  FROM `p07-qualite-eau.eau_marts.fait_prelevement`
  WHERE DIV(date_key, 10000) IN (2024, 2025)
  GROUP BY cd_reseau
  HAVING COUNTIF(mesure_sanitaire) >= 8
),
retenus AS (
  SELECT r.* FROM ref_2023 AS r JOIN suite USING (cd_reseau)
),
mediane AS (
  SELECT APPROX_QUANTILES(taux_ref_2023, 100)[OFFSET(50)] AS mediane_ref FROM retenus
),
groupes AS (
  SELECT
    rt.cd_reseau, rt.classe_taille,
    IF(rt.taux_ref_2023 > m.mediane_ref, 'A. Références 2023 au-dessus de la médiane',
                                         'B. Références 2023 en dessous ou égal') AS groupe
  FROM retenus AS rt CROSS JOIN mediane AS m
),
apres AS (
  SELECT p.reference_prel, p.cd_reseau, p.mesure_sanitaire, p.nc_sanitaire
  FROM `p07-qualite-eau.eau_marts.fait_prelevement` AS p
  WHERE DIV(p.date_key, 10000) IN (2024, 2025)
),
ensemble AS (
  SELECT g.groupe, 'Toutes tailles' AS classe_taille,
         COUNT(DISTINCT g.cd_reseau) AS nb_reseaux,
         COUNT(DISTINCT IF(a.mesure_sanitaire, a.reference_prel, NULL)) AS nb_prelevements_2024_2025,
         COUNT(DISTINCT IF(a.nc_sanitaire,     a.reference_prel, NULL)) AS nb_nc_limites_2024_2025
  FROM apres AS a JOIN groupes AS g USING (cd_reseau)
  GROUP BY g.groupe
),
par_classe AS (
  SELECT g.groupe, g.classe_taille,
         COUNT(DISTINCT g.cd_reseau) AS nb_reseaux,
         COUNT(DISTINCT IF(a.mesure_sanitaire, a.reference_prel, NULL)) AS nb_prelevements_2024_2025,
         COUNT(DISTINCT IF(a.nc_sanitaire,     a.reference_prel, NULL)) AS nb_nc_limites_2024_2025
  FROM apres AS a JOIN groupes AS g USING (cd_reseau)
  GROUP BY g.groupe, g.classe_taille
),
tout AS (
  SELECT *, SAFE_DIVIDE(nb_nc_limites_2024_2025, nb_prelevements_2024_2025) AS taux FROM ensemble
  UNION ALL
  SELECT *, SAFE_DIVIDE(nb_nc_limites_2024_2025, nb_prelevements_2024_2025) AS taux FROM par_classe
)
SELECT
  t.classe_taille,
  t.groupe,
  t.nb_reseaux,
  t.nb_prelevements_2024_2025,
  t.nb_nc_limites_2024_2025,
  ROUND(100 * t.taux, 2) AS taux_limites_2024_2025_pct,
  ROUND(SAFE_DIVIDE(
          MAX(IF(STARTS_WITH(t.groupe, 'A'), t.taux, NULL)) OVER (PARTITION BY t.classe_taille),
          MAX(IF(STARTS_WITH(t.groupe, 'B'), t.taux, NULL)) OVER (PARTITION BY t.classe_taille)), 2) AS rapport_A_sur_B,
  ROUND(100 * (SELECT mediane_ref FROM mediane), 2) AS mediane_ref_2023_pct
FROM tout AS t
ORDER BY t.classe_taille = 'Toutes tailles' DESC, t.classe_taille, t.groupe;
