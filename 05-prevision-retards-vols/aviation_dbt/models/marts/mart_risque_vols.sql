{{ config(materialized='table') }}

-- Scoring des vols du 4e trimestre 2013 par le modele d'exploitation.
-- PERIODE DE TEST : le modele n'a jamais vu ces vols (entraine sur janvier-septembre).
-- Dependance non declaree a dbt : le modele BigQuery ML
-- `aviation.modele_exploitation` doit exister au prealable
-- (voir analyses/ml_02_modele_exploitation.sql).

with vols_test as (

    select
        date_heure,
        mois_libelle,
        saison,
        jour_semaine,
        cast(heure_ny as string) as heure_ny,
        nom_compagnie,
        aeroport_depart,
        aeroport_arrivee,
        nom_aeroport_arrivee,
        distance_miles,
        visibilite,
        vitesse_vent,
        precipitations,
        est_retard_depart,
        est_retard_arrivee,
        retard_depart_min
    from {{ ref('fait_vols_enrichi') }}
    where mois >= 10
      and visibilite     is not null
      and vitesse_vent   is not null
      and precipitations is not null

),

scores as (

    select
        date_heure,
        mois_libelle,
        saison,
        jour_semaine,
        cast(heure_ny as int64) as heure_ny,
        nom_compagnie,
        aeroport_depart,
        aeroport_arrivee,
        nom_aeroport_arrivee,
        distance_miles,
        visibilite,
        vitesse_vent,
        precipitations,
        est_retard_depart,
        est_retard_arrivee,
        retard_depart_min,
        (select p.prob
         from unnest(predicted_est_retard_depart_probs) as p
         where cast(p.label as string) = '1') as risque_predit
    from ml.predict(
        model `magnetic-cairn-424318-e3.aviation.modele_exploitation`,
        (select * from vols_test)
    )

)

select
    *,
    cast(floor(risque_predit * 10) as int64) * 10 as tranche_risque_pct,
    concat(
        lpad(cast(cast(floor(risque_predit * 10) as int64) * 10 as string), 2, '0'),
        ' - ',
        cast(cast(floor(risque_predit * 10) as int64) * 10 + 10 as string),
        ' %'
    )                                             as tranche_risque_libelle,
    case
        when risque_predit < 0.15 then '1. Faible'
        when risque_predit < 0.25 then '2. Modere'
        when risque_predit < 0.40 then '3. Eleve'
        else                           '4. Tres eleve'
    end                                           as niveau_risque
from scores