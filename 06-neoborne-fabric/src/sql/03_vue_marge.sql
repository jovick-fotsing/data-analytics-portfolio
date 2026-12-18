/* ============================================================
   WH_Gold - Chapitre 5.2 - Script 3 : la vue de la marge
   ============================================================ */
CREATE OR ALTER VIEW dbo.v_marge_sessions
AS
SELECT
    f.session_id,
    d.[date],
    d.annee_mois,
    f.periode_tarifaire,
    p.station_id,
    p.nom_station,
    p.ville,
    p.type_site,
    p.classe_puissance,
    o.code_offre,
    f.energie_kwh,
    f.montant_ht_eur,
    f.cout_energie_ht_eur,
    f.marge_energie_ht_eur,
    CASE WHEN f.energie_kwh > 0
         THEN CAST(f.cout_energie_ht_eur / f.energie_kwh * 1000 AS DECIMAL(8,2)) END AS prix_spot_eur_mwh
FROM dbo.fait_sessions            AS f
JOIN dbo.dim_date                 AS d ON d.date_key  = f.date_key
JOIN dbo.dim_point_de_charge      AS p ON p.point_key = f.point_key
JOIN dbo.dim_offre                AS o ON o.offre_key = f.offre_key
WHERE f.marge_energie_ht_eur IS NOT NULL;
