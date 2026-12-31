-- H5 : les réseaux qui dépassent souvent les RÉFÉRENCES de qualité (voyants orange)
--      dépassent aussi plus souvent les LIMITES sanitaires (voyants rouges).
-- Confirmée si le taux de dépassement des limites du groupe « au-dessus de la médiane »
-- est au moins 2 fois celui du groupe « en dessous ».
-- Méthode :
--   1. Pour chaque réseau avec assez de données (au moins 12 prélèvements sur 2023-2025),
--      taux de dépassement des références = prélèvements hors référence ÷ prélèvements où une référence a été mesurée.
--   2. Médiane de ce taux, puis deux groupes : au-dessus / en dessous ou égal.
--   3. Taux de dépassement des limites de chaque groupe (somme puis division, un prélèvement compté une fois par groupe).
--   4. Même calcul dans chaque classe de taille, pour vérifier que l'effet ne vient pas seulement
--      du fait que les petits réseaux dépassent à la fois les références et les limites (piège de H1/H3).
WITH par_reseau AS (
  SELECT
    p.cd_reseau,
    CASE
      WHEN r.population_desservie < 500    THEN '1. Moins de 500 hab.'
      WHEN r.population_desservie <= 10000 THEN '2. De 500 à 10 000 hab.'
      ELSE                                      '3. Plus de 10 000 hab.'
    END AS classe_taille,
    SAFE_DIVIDE(COUNTIF(p.nc_fonctionnement), COUNTIF(p.mesure_fonctionnement)) AS taux_ref
  FROM `p07-qualite-eau.eau_marts.fait_prelevement` AS p
  JOIN `p07-qualite-eau.eau_marts.dim_reseau` AS r USING (cd_reseau)
  WHERE r.donnees_suffisantes AND r.population_desservie > 0
  GROUP BY p.cd_reseau, classe_taille
  HAVING COUNTIF(p.mesure_fonctionnement) > 0
),
mediane AS (
  SELECT APPROX_QUANTILES(taux_ref, 100)[OFFSET(50)] AS mediane_ref FROM par_reseau
),
groupes AS (
  SELECT
    pr.cd_reseau, pr.classe_taille,
    IF(pr.taux_ref > m.mediane_ref, 'A. Références au-dessus de la médiane',
                                    'B. Références en dessous ou égal') AS groupe
  FROM par_reseau AS pr CROSS JOIN mediane AS m
),
-- Toutes tailles confondues : un prélèvement compté une fois par groupe
ensemble AS (
  SELECT g.groupe, 'Toutes tailles' AS classe_taille,
         COUNT(DISTINCT g.cd_reseau) AS nb_reseaux,
         COUNT(DISTINCT IF(p.mesure_sanitaire, p.reference_prel, NULL)) AS nb_prelevements,
         COUNT(DISTINCT IF(p.nc_sanitaire,     p.reference_prel, NULL)) AS nb_nc_limites
  FROM `p07-qualite-eau.eau_marts.fait_prelevement` AS p
  JOIN groupes AS g USING (cd_reseau)
  GROUP BY g.groupe
),
-- Par classe de taille
par_classe AS (
  SELECT g.groupe, g.classe_taille,
         COUNT(DISTINCT g.cd_reseau) AS nb_reseaux,
         COUNT(DISTINCT IF(p.mesure_sanitaire, p.reference_prel, NULL)) AS nb_prelevements,
         COUNT(DISTINCT IF(p.nc_sanitaire,     p.reference_prel, NULL)) AS nb_nc_limites
  FROM `p07-qualite-eau.eau_marts.fait_prelevement` AS p
  JOIN groupes AS g USING (cd_reseau)
  GROUP BY g.groupe, g.classe_taille
),
tout AS (
  SELECT *, SAFE_DIVIDE(nb_nc_limites, nb_prelevements) AS taux FROM ensemble
  UNION ALL
  SELECT *, SAFE_DIVIDE(nb_nc_limites, nb_prelevements) AS taux FROM par_classe
)
SELECT
  t.classe_taille,
  t.groupe,
  t.nb_reseaux,
  t.nb_prelevements,
  t.nb_nc_limites,
  ROUND(100 * t.taux, 2) AS taux_limites_pct,
  ROUND(SAFE_DIVIDE(
          MAX(IF(STARTS_WITH(t.groupe, 'A'), t.taux, NULL)) OVER (PARTITION BY t.classe_taille),
          MAX(IF(STARTS_WITH(t.groupe, 'B'), t.taux, NULL)) OVER (PARTITION BY t.classe_taille)), 2) AS rapport_A_sur_B,
  ROUND(100 * (SELECT mediane_ref FROM mediane), 2) AS mediane_ref_pct
FROM tout AS t
ORDER BY t.classe_taille = 'Toutes tailles' DESC, t.classe_taille, t.groupe;
