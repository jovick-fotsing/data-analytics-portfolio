-- H1 : les petits réseaux (< 500 habitants) ont un taux de non-conformité bactériologique
--      au moins 2 fois supérieur à celui des grands réseaux (> 10 000 habitants).
-- Méthode : classes de taille selon la population desservie (dim_reseau), taux = prélèvements non
-- conformes en bactériologie ÷ prélèvements où la bactériologie a été mesurée (code S exclu),
-- période 2023-2025. Un prélèvement partagé par plusieurs réseaux d'une même classe compte une fois.
-- Marge d'erreur à 95 % : 1,96 × racine( taux × (1 − taux) ÷ nombre de prélèvements ).
WITH classes AS (
  SELECT
    cd_reseau,
    CASE
      WHEN population_desservie < 500    THEN '1. Moins de 500 hab.'
      WHEN population_desservie <= 10000 THEN '2. De 500 à 10 000 hab.'
      ELSE                                    '3. Plus de 10 000 hab.'
    END AS classe_taille
  FROM `p07-qualite-eau.eau_marts.dim_reseau`
  WHERE population_desservie > 0          -- réseaux sans population connue exclus
),
nb_reseaux AS (
  SELECT classe_taille, COUNT(*) AS nb_reseaux FROM classes GROUP BY classe_taille
),
prelevements AS (
  SELECT DISTINCT c.classe_taille, p.reference_prel, p.mesure_bacterio, p.nc_bacterio_limite
  FROM `p07-qualite-eau.eau_marts.fait_prelevement` AS p
  JOIN classes AS c USING (cd_reseau)
),
taux AS (
  SELECT
    classe_taille,
    COUNTIF(mesure_bacterio)    AS nb_prelevements_bacterio,
    COUNTIF(nc_bacterio_limite) AS nb_non_conformes,
    SAFE_DIVIDE(COUNTIF(nc_bacterio_limite), COUNTIF(mesure_bacterio)) AS taux
  FROM prelevements
  GROUP BY classe_taille
)
SELECT
  t.classe_taille,
  n.nb_reseaux,
  t.nb_prelevements_bacterio,
  t.nb_non_conformes,
  ROUND(100 * t.taux, 2) AS taux_nc_bacterio_pct,
  ROUND(100 * 1.96 * SQRT(t.taux * (1 - t.taux) / t.nb_prelevements_bacterio), 2) AS marge_erreur_pct
FROM taux AS t
JOIN nb_reseaux AS n USING (classe_taille)
ORDER BY t.classe_taille;
