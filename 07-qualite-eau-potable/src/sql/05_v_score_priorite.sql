-- K12 : score de priorité sur 100 des réseaux du portefeuille ayant assez de données.
-- Chaque critère est converti en rang centile (0 = le plus favorable, 1 = le plus défavorable),
-- puis pondéré (poids validés par le sponsor, lus dans config.py).
CREATE OR REPLACE VIEW `{projet}.{dataset}.v_score_priorite` AS
WITH eligibles AS (
  SELECT *
  FROM `{projet}.{dataset}.v_indicateurs_reseau`
  WHERE dans_portefeuille AND donnees_suffisantes
),
centiles AS (
  SELECT
    *,
    PERCENT_RANK() OVER (ORDER BY taux_nc_sanitaire)      AS centile_gravite,
    PERCENT_RANK() OVER (ORDER BY population_desservie)   AS centile_population,
    PERCENT_RANK() OVER (ORDER BY nb_mois_nc_sanitaire)   AS centile_repetition,
    PERCENT_RANK() OVER (ORDER BY taux_nc_fonctionnement) AS centile_fonctionnement
  FROM eligibles
)
SELECT
  *,
  ROUND(  {poids_gravite_sanitaire} * centile_gravite
        + {poids_population}        * centile_population
        + {poids_repetition}        * centile_repetition
        + {poids_fonctionnement}    * centile_fonctionnement, 1) AS score_priorite,
  RANK() OVER (ORDER BY   {poids_gravite_sanitaire} * centile_gravite
                        + {poids_population}        * centile_population
                        + {poids_repetition}        * centile_repetition
                        + {poids_fonctionnement}    * centile_fonctionnement DESC) AS rang
FROM centiles;
