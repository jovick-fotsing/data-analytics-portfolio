-- Analyse de sensibilité du score de priorité K12 (prévue dans le dictionnaire des KPI).
-- Question : si on change les poids 40/30/20/10, le top 10 des réseaux du portefeuille change-t-il beaucoup ?
-- Méthode : on garde les 4 rangs centiles calculés dans v_score_priorite et on recalcule
-- le score avec 6 jeux de poids. Pour chaque scénario :
--   - nb_communs_top10 : combien des 10 réseaux du top 10 de référence restent dans le nouveau top 10 ;
--   - pire_rang_top10_ref : le moins bon rang obtenu par un réseau du top 10 de référence ;
--   - nb_communs_top50 : même chose sur le top 50 (liste plus large pour le terrain).
WITH scenarios AS (
  SELECT * FROM UNNEST([
    STRUCT('0. Référence 40/30/20/10'            AS scenario, 40 AS w_grav, 30 AS w_pop, 20 AS w_rep, 10 AS w_fonc),
    STRUCT('1. Plus de gravité 50/25/15/10',      50, 25, 15, 10),
    STRUCT('2. Plus de population 35/40/15/10',   35, 40, 15, 10),
    STRUCT('3. Plus de répétition 35/25/30/10',   35, 25, 30, 10),
    STRUCT('4. Sans fonctionnement 45/33/22/0',   45, 33, 22, 0),
    STRUCT('5. Poids égaux 25/25/25/25',          25, 25, 25, 25)
  ])
),
scores AS (
  SELECT
    s.scenario, v.cd_reseau,
    RANK() OVER (PARTITION BY s.scenario ORDER BY
        s.w_grav * v.centile_gravite + s.w_pop * v.centile_population
      + s.w_rep  * v.centile_repetition + s.w_fonc * v.centile_fonctionnement DESC) AS rang
  FROM `p07-qualite-eau.eau_marts.v_score_priorite` AS v
  CROSS JOIN scenarios AS s
),
reference AS (
  SELECT cd_reseau, rang AS rang_ref FROM scores WHERE scenario LIKE '0.%'
),
-- Nombre de réseaux classés, calculé à part (BigQuery refuse une sous-requête dans le SELECT final)
total AS (
  SELECT COUNT(*) AS nb_reseaux_classes FROM reference
)
SELECT
  sc.scenario,
  ANY_VALUE(t.nb_reseaux_classes) AS nb_reseaux_classes,
  COUNTIF(r.rang_ref <= 10 AND sc.rang <= 10) AS nb_communs_top10,
  MAX(IF(r.rang_ref <= 10, sc.rang, NULL))    AS pire_rang_top10_ref,
  COUNTIF(r.rang_ref <= 50 AND sc.rang <= 50) AS nb_communs_top50
FROM scores AS sc
JOIN reference AS r USING (cd_reseau)
CROSS JOIN total AS t
GROUP BY sc.scenario
ORDER BY sc.scenario;
