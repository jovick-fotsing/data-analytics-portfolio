{{ config(materialized='table') }}

with vols as (

    select * from {{ ref('fait_vols') }}

),

aeroports as (

    select * from {{ ref('stg_airports') }}

),

enrichi as (

    select
        -- ── Temps ────────────────────────────────────────────────
        v.date_heure,
        v.annee,
        v.mois,
        v.jour,
        extract(hour from v.date_heure at time zone 'America/New_York')  as heure_ny,
        format_timestamp('%A', v.date_heure, 'America/New_York')         as jour_semaine,
        case
            when v.mois in (12, 1, 2) then 'Hiver'
            when v.mois in (3, 4, 5)  then 'Printemps'
            when v.mois in (6, 7, 8)  then 'Ete'
            else                           'Automne'
        end                                                              as saison,

        case v.mois
            when  1 then '01 Janvier'
            when  2 then '02 Fevrier'
            when  3 then '03 Mars'
            when  4 then '04 Avril'
            when  5 then '05 Mai'
            when  6 then '06 Juin'
            when  7 then '07 Juillet'
            when  8 then '08 Aout'
            when  9 then '09 Septembre'
            when 10 then '10 Octobre'
            when 11 then '11 Novembre'
            else         '12 Decembre'
        end                                                              as mois_libelle,

        -- ── Compagnie & aéroports ────────────────────────────────
        v.code_compagnie,
        v.nom_compagnie,
        v.aeroport_depart,
        v.aeroport_arrivee,
        a.nom_aeroport                                                   as nom_aeroport_arrivee,  

        -- ── Mesures brutes ───────────────────────────────────────
        v.retard_depart_min,
        v.retard_arrivee_min,
        v.distance_miles,
        v.duree_vol_min,

        -- ── Indicateurs de ponctualité (seuil 15 min, norme DOT) ─
        cast(v.retard_depart_min  > 15 as int64)                         as est_retard_depart,
        cast(v.retard_arrivee_min > 15 as int64)                         as est_retard_arrivee,
        v.retard_depart_min - v.retard_arrivee_min                       as rattrapage_min,
        case
            when v.retard_depart_min <= 15 and v.retard_arrivee_min <= 15
                then 'A. A l heure'
            when v.retard_depart_min <= 15 and v.retard_arrivee_min >  15
                then 'B. Retard en vol'
            when v.retard_depart_min >  15 and v.retard_arrivee_min <= 15
                then 'C. Rattrape'
            else     'D. Non rattrape'
        end                                                              as scenario_ponctualite,

        -- ── Segmentation distance ────────────────────────────────
        case
            when v.distance_miles <  400 then '1. Court (<400 mi)'
            when v.distance_miles <  800 then '2. Moyen (400-800 mi)'
            when v.distance_miles < 1500 then '3. Long (800-1500 mi)'
            else                              '4. Transcontinental (>1500 mi)'
        end                                                              as tranche_distance,

        -- ── Météo ────────────────────────────────────────────────
        v.temperature_f,
        v.vitesse_vent,
        v.precipitations,
        v.visibilite,
        case
            when v.visibilite is null then '5. Meteo manquante'
            when v.visibilite >= 10   then '1. Degage (>=10 mi)'
            when v.visibilite >= 5    then '2. Reduite (5-10 mi)'
            when v.visibilite >= 2    then '3. Mauvaise (2-5 mi)'
            else                           '4. Tres mauvaise (<2 mi)'
        end                                                              as visibilite_cat

    from vols v
    left join aeroports a
        on v.aeroport_arrivee = a.code_aeroport                          

)

select * from enrichi