-- K1 à K5, France entière, par année.
-- Un prélèvement rattaché à plusieurs réseaux n'est compté qu'une fois (SELECT DISTINCT).
-- Taux = non conformes ÷ prélèvements où le paramètre a été mesuré (code S exclu).
CREATE OR REPLACE VIEW `{projet}.{dataset}.v_taux_france_annee` AS
WITH prelevements AS (
  SELECT DISTINCT
    DIV(date_key, 10000) AS annee,
    reference_prel,
    mesure_sanitaire, nc_sanitaire,
    mesure_bacterio, nc_bacterio_limite,
    mesure_chimique, nc_chimique_limite, nc_chimique_derogation,
    mesure_fonctionnement, nc_fonctionnement
  FROM `{projet}.{dataset}.fait_prelevement`
)
SELECT
  annee,
  COUNT(*)                                                         AS nb_prelevements,          -- K1
  COUNTIF(mesure_sanitaire)                                        AS nb_mesures_sanitaires,
  COUNTIF(nc_sanitaire)                                            AS nb_nc_sanitaires,
  SAFE_DIVIDE(COUNTIF(nc_bacterio_limite), COUNTIF(mesure_bacterio))   AS taux_nc_bacterio,     -- K2
  SAFE_DIVIDE(COUNTIF(nc_chimique_limite), COUNTIF(mesure_chimique))   AS taux_nc_chimique,     -- K3
  SAFE_DIVIDE(COUNTIF(nc_sanitaire), COUNTIF(mesure_sanitaire))        AS taux_nc_sanitaire,    -- K4
  SAFE_DIVIDE(COUNTIF(nc_fonctionnement), COUNTIF(mesure_fonctionnement)) AS taux_nc_fonctionnement, -- K5
  COUNTIF(nc_chimique_derogation)                                  AS nb_derogations
FROM prelevements
GROUP BY annee;
