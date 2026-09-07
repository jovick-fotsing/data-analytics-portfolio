-- Dimension compagnies : code -> nom complet
SELECT
    string_field_0 AS code_compagnie,
    string_field_1    AS nom_compagnie
FROM {{ source('aviation', 'airlines') }}