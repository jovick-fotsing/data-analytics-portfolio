-- Condition du sponsor (décision D11) : les réseaux qui sortent du top 10 quand on retire
-- le critère « fonctionnement » doivent rester visibles sur la page « Alertes ».
-- Visible = alerte sanitaire K13 (au moins 3 mois avec dépassement de limite sur 36)
--           OU niveau d'alerte bactériologique K16 « Rouge » ou « Orange » en 2025.
-- Les rangs centiles de v_score_priorite ne dépendent pas des poids : on recalcule
-- l'ancien classement (40/30/20/10) et le nouveau (45/33/22/0) à partir des mêmes centiles.
WITH rangs AS (
  SELECT
    cd_reseau, nom_reseau, region_nom, population_desservie, nb_mois_nc_sanitaire, alerte_sanitaire,
    RANK() OVER (ORDER BY 40 * centile_gravite + 30 * centile_population
                        + 20 * centile_repetition + 10 * centile_fonctionnement DESC) AS rang_ancien,
    RANK() OVER (ORDER BY 45 * centile_gravite + 33 * centile_population
                        + 22 * centile_repetition DESC)                          AS rang_nouveau
  FROM `p07-qualite-eau.eau_marts.v_score_priorite`
),
k16_2025 AS (
  SELECT
    cd_reseau,
    CASE
      WHEN LOGICAL_OR(nc_bacterio_limite)    THEN 'Rouge'
      WHEN LOGICAL_OR(nc_bacterio_reference) THEN 'Orange'
      ELSE                                        'Normal'
    END AS niveau_k16_2025
  FROM `p07-qualite-eau.eau_marts.fait_prelevement`
  WHERE DIV(date_key, 10000) = 2025
  GROUP BY cd_reseau
)
SELECT
  CASE
    WHEN r.rang_ancien <= 10 AND r.rang_nouveau <= 10 THEN '1. Reste dans le top 10'
    WHEN r.rang_ancien <= 10                          THEN '2. Sort du top 10'
    ELSE                                                   '3. Entre dans le top 10'
  END AS statut,
  r.cd_reseau, r.nom_reseau, r.region_nom,
  ROUND(r.population_desservie) AS habitants,
  r.rang_ancien, r.rang_nouveau,
  r.nb_mois_nc_sanitaire AS mois_en_depassement,
  r.alerte_sanitaire AS alerte_k13,
  IFNULL(k.niveau_k16_2025, 'Pas de contrôle en 2025') AS niveau_k16_2025,
  (r.alerte_sanitaire OR k.niveau_k16_2025 IN ('Rouge', 'Orange')) AS visible_page_alertes
FROM rangs AS r
LEFT JOIN k16_2025 AS k USING (cd_reseau)
WHERE r.rang_ancien <= 10 OR r.rang_nouveau <= 10
ORDER BY statut, r.rang_ancien, r.rang_nouveau;
