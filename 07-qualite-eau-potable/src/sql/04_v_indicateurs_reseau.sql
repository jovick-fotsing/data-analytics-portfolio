-- Indicateurs par réseau sur toute la période 2023-2025 : K4, K5, K6, K9, K13.
CREATE OR REPLACE VIEW `{projet}.{dataset}.v_indicateurs_reseau` AS
SELECT
  r.cd_reseau, r.nom_reseau, r.region_code, r.region_nom,
  IFNULL(r.dans_portefeuille, FALSE) AS dans_portefeuille,
  r.population_desservie,                                                   -- K6
  r.nb_prelevements, r.donnees_suffisantes,
  COUNTIF(p.mesure_sanitaire) AS nb_mesures_sanitaires,
  COUNTIF(p.nc_sanitaire)     AS nb_nc_sanitaires,
  SAFE_DIVIDE(COUNTIF(p.nc_sanitaire), COUNTIF(p.mesure_sanitaire))           AS taux_nc_sanitaire,      -- K4
  SAFE_DIVIDE(COUNTIF(p.nc_fonctionnement), COUNTIF(p.mesure_fonctionnement)) AS taux_nc_fonctionnement, -- K5
  COUNT(DISTINCT IF(p.nc_sanitaire, DIV(p.date_key, 100), NULL))              AS nb_mois_nc_sanitaire,   -- K9 (sur 36)
  COUNT(DISTINCT IF(p.nc_sanitaire, DIV(p.date_key, 100), NULL)) >= {seuil_alerte_mois} AS alerte_sanitaire -- K13
FROM `{projet}.{dataset}.dim_reseau` AS r
LEFT JOIN `{projet}.{dataset}.fait_prelevement` AS p USING (cd_reseau)
GROUP BY r.cd_reseau, r.nom_reseau, r.region_code, r.region_nom, r.dans_portefeuille,
         r.population_desservie, r.nb_prelevements, r.donnees_suffisantes;
