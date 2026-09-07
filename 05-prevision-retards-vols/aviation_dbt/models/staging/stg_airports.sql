-- Dimension aéroports : code FAA -> nom, position
SELECT
    faa   AS code_aeroport,
    name  AS nom_aeroport,
    lat   AS latitude,
    lon   AS longitude,
    alt   AS altitude,
    tzone AS fuseau_horaire
FROM {{ source('aviation', 'airports') }}