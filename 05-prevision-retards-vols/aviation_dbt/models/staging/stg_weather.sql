-- Dimension météo : conditions horaires par aéroport d'origine
SELECT
    origin      AS aeroport,
    time_hour   AS date_heure,
    temp        AS temperature_f,
    humid       AS humidite,
    wind_speed  AS vitesse_vent,
    precip      AS precipitations,
    visib       AS visibilite
FROM {{ source('aviation', 'weather') }}