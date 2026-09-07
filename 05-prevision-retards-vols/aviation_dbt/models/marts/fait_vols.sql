-- Table de faits : un vol enrichi de ses dimensions (compagnie, météo)
-- Grain : une ligne = un vol

SELECT
    f.date_heure,
    f.annee,
    f.mois,
    f.jour,

    -- Compagnie (jointure simple sur le code)
    f.code_compagnie,
    a.nom_compagnie,

    -- Aéroports
    f.aeroport_depart,
    f.aeroport_arrivee,

    -- Retards (les mesures)
    f.retard_depart_min,
    f.retard_arrivee_min,

    -- Météo au départ (jointure sur aéroport + heure)
    w.temperature_f,
    w.vitesse_vent,
    w.precipitations,
    w.visibilite,

    -- Contexte
    f.distance_miles,
    f.duree_vol_min

FROM {{ ref('stg_flights') }} AS f

-- Jointure compagnie : 1 seul critère (le code)
LEFT JOIN {{ ref('stg_airlines') }} AS a
    ON f.code_compagnie = a.code_compagnie

-- Jointure météo : 2 critères (aéroport ET heure) — la clé composite
LEFT JOIN {{ ref('stg_weather') }} AS w
    ON f.aeroport_depart = w.aeroport
   AND f.date_heure = w.date_heure