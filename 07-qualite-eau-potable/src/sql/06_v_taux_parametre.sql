-- K10 : taux de dépassement par paramètre, région et année.
-- Règle d'or : on additionne d'abord, on divise à la fin (jamais de moyenne de taux).
CREATE OR REPLACE VIEW `{projet}.{dataset}.v_taux_parametre` AS
SELECT
  a.cd_parametre, p.libelle, p.famille,
  a.region_code, a.annee, a.dans_portefeuille,
  SUM(a.nb_analyses)     AS nb_analyses,
  SUM(a.nb_depassements) AS nb_depassements,
  SAFE_DIVIDE(SUM(a.nb_depassements), SUM(a.nb_analyses)) AS taux_depassement
FROM `{projet}.{dataset}.agg_analyses_limite` AS a
LEFT JOIN `{projet}.{dataset}.dim_parametre` AS p USING (cd_parametre)
GROUP BY a.cd_parametre, p.libelle, p.famille, a.region_code, a.annee, a.dans_portefeuille;
