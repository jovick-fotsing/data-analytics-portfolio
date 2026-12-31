-- Détail : rang de chaque réseau du top 10 de référence dans les 6 scénarios de poids.
-- Un réseau dont le rang reste sous 10 partout est une priorité « robuste » ;
-- un réseau qui sort loin du top 10 dans un scénario dépend fortement du choix des poids.
WITH scenarios AS (
  SELECT * FROM UNNEST([
    STRUCT('s0' AS code, 40 AS w_grav, 30 AS w_pop, 20 AS w_rep, 10 AS w_fonc),
    STRUCT('s1', 50, 25, 15, 10),
    STRUCT('s2', 35, 40, 15, 10),
    STRUCT('s3', 35, 25, 30, 10),
    STRUCT('s4', 45, 33, 22, 0),
    STRUCT('s5', 25, 25, 25, 25)
  ])
),
scores AS (
  SELECT
    s.code, v.cd_reseau, v.nom_reseau, v.region_nom, v.population_desservie,
    RANK() OVER (PARTITION BY s.code ORDER BY
        s.w_grav * v.centile_gravite + s.w_pop * v.centile_population
      + s.w_rep  * v.centile_repetition + s.w_fonc * v.centile_fonctionnement DESC) AS rang
  FROM `p07-qualite-eau.eau_marts.v_score_priorite` AS v
  CROSS JOIN scenarios AS s
)
SELECT
  cd_reseau,
  ANY_VALUE(nom_reseau) AS nom_reseau,
  ANY_VALUE(region_nom) AS region,
  ROUND(ANY_VALUE(population_desservie)) AS habitants,
  MAX(IF(code = 's0', rang, NULL)) AS rang_reference,
  MAX(IF(code = 's1', rang, NULL)) AS rang_plus_gravite,
  MAX(IF(code = 's2', rang, NULL)) AS rang_plus_population,
  MAX(IF(code = 's3', rang, NULL)) AS rang_plus_repetition,
  MAX(IF(code = 's4', rang, NULL)) AS rang_sans_fonctionnement,
  MAX(IF(code = 's5', rang, NULL)) AS rang_poids_egaux,
  MAX(rang) AS pire_rang
FROM scores
GROUP BY cd_reseau
HAVING MAX(IF(code = 's0', rang, NULL)) <= 10
ORDER BY rang_reference;
