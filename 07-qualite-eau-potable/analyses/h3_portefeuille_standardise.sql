-- H3 : le portefeuille (Occitanie, Nouvelle-Aquitaine, Auvergne-Rhône-Alpes) a un taux de non-conformité
--      sanitaire proche du reste de la France (écart relatif inférieur à 20 %), 2023-2025.
-- Piège à neutraliser : la taille des réseaux. H1 a montré que les petits réseaux ont un taux 30 fois
-- plus élevé. Si le portefeuille n'a pas la même proportion de petits réseaux que le reste de la France,
-- la comparaison brute mélange « effet région » et « effet taille ».
-- Méthode : taux par classe de taille, puis TAUX STANDARDISÉ = taux de chaque classe pondéré par la
-- structure de la France entière (même « mélange » de tailles pour les deux périmètres).
WITH classes AS (
  SELECT
    cd_reseau,
    IFNULL(dans_portefeuille, FALSE) AS portefeuille,
    CASE
      WHEN population_desservie < 500    THEN '1. Moins de 500 hab.'
      WHEN population_desservie <= 10000 THEN '2. De 500 à 10 000 hab.'
      ELSE                                    '3. Plus de 10 000 hab.'
    END AS classe_taille
  FROM `p07-qualite-eau.eau_marts.dim_reseau`
  WHERE population_desservie > 0
),
prelevements AS (
  SELECT DISTINCT
    IF(c.portefeuille, 'Portefeuille', 'Reste de la France') AS perimetre,
    c.classe_taille, p.reference_prel, p.mesure_sanitaire, p.nc_sanitaire
  FROM `p07-qualite-eau.eau_marts.fait_prelevement` AS p
  JOIN classes AS c USING (cd_reseau)
),
par_classe AS (
  SELECT perimetre, classe_taille,
         COUNTIF(mesure_sanitaire) AS nb_mesures, COUNTIF(nc_sanitaire) AS nb_non_conformes
  FROM prelevements
  GROUP BY perimetre, classe_taille
),
structure_france AS (
  SELECT classe_taille, SUM(nb_mesures) / SUM(SUM(nb_mesures)) OVER () AS poids_france
  FROM par_classe
  GROUP BY classe_taille
)
-- 1. Détail par classe de taille
SELECT
  perimetre, classe_taille, nb_mesures, nb_non_conformes,
  ROUND(100 * SAFE_DIVIDE(nb_non_conformes, nb_mesures), 2)                 AS taux_pct,
  ROUND(100 * nb_mesures / SUM(nb_mesures) OVER (PARTITION BY perimetre), 1) AS part_des_prelevements_pct
FROM par_classe

UNION ALL
-- 2. Taux brut (sans ajustement)
SELECT perimetre, '= Taux brut', SUM(nb_mesures), SUM(nb_non_conformes),
       ROUND(100 * SAFE_DIVIDE(SUM(nb_non_conformes), SUM(nb_mesures)), 2), 100
FROM par_classe
GROUP BY perimetre

UNION ALL
-- 3. Taux standardisé (structure de tailles de la France entière)
SELECT pc.perimetre, '= Taux standardisé', NULL, NULL,
       ROUND(100 * SUM(SAFE_DIVIDE(pc.nb_non_conformes, pc.nb_mesures) * s.poids_france), 2), NULL
FROM par_classe AS pc
JOIN structure_france AS s USING (classe_taille)
GROUP BY pc.perimetre

ORDER BY perimetre, classe_taille;
