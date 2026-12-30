-- K2, K4, K5 par région (région principale du réseau) et par année.
-- Un prélèvement qui alimente plusieurs réseaux d'une même région n'y est compté qu'une fois.
CREATE OR REPLACE VIEW `{projet}.{dataset}.v_taux_region_annee` AS
WITH prelevements AS (
  SELECT DISTINCT
    r.region_code, r.region_nom,
    DIV(p.date_key, 10000) AS annee,
    p.reference_prel,
    p.mesure_sanitaire, p.nc_sanitaire,
    p.mesure_bacterio, p.nc_bacterio_limite,
    p.mesure_fonctionnement, p.nc_fonctionnement
  FROM `{projet}.{dataset}.fait_prelevement` AS p
  JOIN `{projet}.{dataset}.dim_reseau` AS r USING (cd_reseau)
  WHERE r.region_code IS NOT NULL
)
SELECT
  region_code, region_nom, annee,
  region_code IN ({regions_portefeuille}) AS region_du_portefeuille,
  COUNT(*) AS nb_prelevements,
  SAFE_DIVIDE(COUNTIF(nc_bacterio_limite), COUNTIF(mesure_bacterio))      AS taux_nc_bacterio,
  SAFE_DIVIDE(COUNTIF(nc_sanitaire), COUNTIF(mesure_sanitaire))           AS taux_nc_sanitaire,
  SAFE_DIVIDE(COUNTIF(nc_fonctionnement), COUNTIF(mesure_fonctionnement)) AS taux_nc_fonctionnement
FROM prelevements
GROUP BY region_code, region_nom, annee;
