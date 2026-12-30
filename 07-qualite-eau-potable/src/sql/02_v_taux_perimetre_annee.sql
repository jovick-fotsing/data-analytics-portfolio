-- K4 et K11 : portefeuille AquaNova (fictif) comparé au reste de la France, par année.
-- Un réseau est « portefeuille » s'il dessert au moins une commune des 3 régions simulées.
CREATE OR REPLACE VIEW `{projet}.{dataset}.v_taux_perimetre_annee` AS
WITH prelevements AS (
  SELECT DISTINCT
    IF(IFNULL(r.dans_portefeuille, FALSE), 'Portefeuille', 'Reste de la France') AS perimetre,
    DIV(p.date_key, 10000) AS annee,
    p.reference_prel,
    p.mesure_sanitaire, p.nc_sanitaire,
    p.mesure_bacterio, p.nc_bacterio_limite,
    p.mesure_fonctionnement, p.nc_fonctionnement
  FROM `{projet}.{dataset}.fait_prelevement` AS p
  JOIN `{projet}.{dataset}.dim_reseau` AS r USING (cd_reseau)
),
taux AS (
  SELECT
    perimetre, annee,
    COUNT(*) AS nb_prelevements,
    SAFE_DIVIDE(COUNTIF(nc_sanitaire), COUNTIF(mesure_sanitaire))           AS taux_nc_sanitaire,
    SAFE_DIVIDE(COUNTIF(nc_bacterio_limite), COUNTIF(mesure_bacterio))      AS taux_nc_bacterio,
    SAFE_DIVIDE(COUNTIF(nc_fonctionnement), COUNTIF(mesure_fonctionnement)) AS taux_nc_fonctionnement
  FROM prelevements
  GROUP BY perimetre, annee
)
SELECT
  t.*,
  -- K11 : écart relatif du portefeuille par rapport au reste de la France
  IF(t.perimetre = 'Portefeuille',
     SAFE_DIVIDE(t.taux_nc_sanitaire - reste.taux_nc_sanitaire, reste.taux_nc_sanitaire),
     NULL) AS ecart_relatif_vs_reste
FROM taux AS t
LEFT JOIN taux AS reste
  ON reste.annee = t.annee AND reste.perimetre = 'Reste de la France';
