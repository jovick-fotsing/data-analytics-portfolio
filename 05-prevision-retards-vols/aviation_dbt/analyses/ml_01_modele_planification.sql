CREATE OR REPLACE MODEL `magnetic-cairn-424318-e3.aviation.modele_planification`
OPTIONS(
  model_type         = 'LOGISTIC_REG',
  input_label_cols   = ['est_retard_depart'],
  auto_class_weights = FALSE,
  data_split_method  = 'NO_SPLIT'
) AS
SELECT
  est_retard_depart,
  CAST(heure_ny AS STRING) AS heure_ny,
  jour_semaine,
  saison,
  nom_compagnie,
  aeroport_depart,
  distance_miles
FROM `magnetic-cairn-424318-e3.aviation.fait_vols_enrichi`
WHERE mois <= 9
  AND visibilite     IS NOT NULL
  AND vitesse_vent   IS NOT NULL
  AND precipitations IS NOT NULL;