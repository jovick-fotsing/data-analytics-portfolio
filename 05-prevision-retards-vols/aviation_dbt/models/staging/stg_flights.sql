-- Modèle staging : nettoyage de la table brute "flights"
-- On sélectionne et renomme proprement les colonnes utiles à l'analyse des retards.

SELECT
    -- Identifiants temporels
    year        AS annee,
    month       AS mois,
    day         AS jour,
    time_hour   AS date_heure,

    -- Dimensions
    carrier     AS code_compagnie,
    origin      AS aeroport_depart,
    dest        AS aeroport_arrivee,
    tailnum     AS avion,

    -- Mesures de retard (en minutes)
    dep_delay   AS retard_depart_min,
    arr_delay   AS retard_arrivee_min,

    -- Contexte
    distance    AS distance_miles,
    air_time    AS duree_vol_min

FROM {{ source('aviation', 'flights') }}

-- On écarte les vols annulés (pas de retard d'arrivée mesuré)
WHERE arr_delay IS NOT NULL