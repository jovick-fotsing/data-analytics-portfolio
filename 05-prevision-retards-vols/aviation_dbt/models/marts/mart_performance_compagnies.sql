{{ config(materialized='table') }}

with base as (

    select
        nom_compagnie,
        heure_ny,
        saison,
        visibilite_cat,
        est_retard_depart,
        est_retard_arrivee,
        retard_arrivee_min
    from {{ ref('fait_vols_enrichi') }}

),

-- Taux de retard de reference, par conditions d'exploitation
reference_conditions as (

    select
        heure_ny,
        saison,
        visibilite_cat,
        count(*)               as n_cellule,
        avg(est_retard_depart) as taux_reference
    from base
    group by heure_ny, saison, visibilite_cat
    having count(*) >= 30

),

agrege as (

    select
        b.nom_compagnie,
        count(*)                  as nb_vols,
        sum(b.est_retard_depart)  as nb_retards_depart,
        sum(b.est_retard_arrivee) as nb_retards_arrivee,
        avg(b.est_retard_depart)  as taux_retard_depart,
        avg(b.est_retard_arrivee) as taux_retard_arrivee,
        avg(b.retard_arrivee_min) as retard_arrivee_moyen,
        avg(case when b.est_retard_arrivee = 1 then b.retard_arrivee_min end) as gravite,
        sum(r.taux_reference)     as retards_attendus
    from base b
    inner join reference_conditions r
        using (heure_ny, saison, visibilite_cat)
    group by b.nom_compagnie
    having count(*) >= 365

)

select
    nom_compagnie,
    nb_vols,
    nb_retards_depart,
    nb_retards_arrivee,
    round(100 * taux_retard_depart,  1)                         as taux_retard_depart_pct,
    round(100 * taux_retard_arrivee, 1)                         as taux_retard_arrivee_pct,
    round(retard_arrivee_moyen, 1)                              as retard_arrivee_moyen_min,
    round(gravite, 1)                                           as gravite_min,
    round(100 * retards_attendus / nb_vols, 1)                  as taux_attendu_pct,
    round(safe_divide(nb_retards_depart, retards_attendus), 2)  as ratio_obs_att,
    cast(round(nb_retards_depart - retards_attendus) as int64)  as retards_excedentaires,
    round(
        100 * greatest(nb_retards_depart - retards_attendus, 0.0)
            / sum(greatest(nb_retards_depart - retards_attendus, 0.0)) over ()
    , 1)                                                        as part_excedent_pct
from agrege
order by ratio_obs_att desc