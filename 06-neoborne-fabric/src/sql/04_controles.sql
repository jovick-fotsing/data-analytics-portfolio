/* ============================================================
   WH_Gold - Chapitre 5.2 - Script 4 : les contrôles après chargement
   Les chiffres attendus sont en commentaire.
   ============================================================ */

-- 1. Le grain : autant de lignes que dans silver, et aucune session en double
SELECT COUNT(*) AS lignes, COUNT(DISTINCT session_id) AS sessions
FROM dbo.fait_sessions;                                         -- 402 996 / 402 996

SELECT COUNT(*) AS lignes FROM dbo.fait_maintenance;            -- 6 729

-- 2. Les totaux n'ont pas bougé depuis silver
SELECT CAST(SUM(energie_kwh) / 1000 AS DECIMAL(10,1)) AS mwh,   -- 12 208,6
       CAST(SUM(montant_ttc_eur) AS DECIMAL(12,0))   AS ca_ttc  -- 6 306 729
FROM dbo.fait_sessions;

-- 3. Où vont les sessions sans abonné
SELECT abonne_key, COUNT(*) AS sessions
FROM dbo.fait_sessions
WHERE abonne_key < 0
GROUP BY abonne_key;                                            -- -1 : 60 442 (carte) ; -2 : 764 (badge inconnu)

SELECT SUM(CAST(version_abonne_approchee AS INT)) AS hors_dates
FROM dbo.fait_sessions;                                         -- 6 139

-- 4. AB-000027 : mars en Essentiel, mai en Plus
SELECT f.session_id, f.montant_ttc_eur, a.offre, a.date_debut, a.date_fin
FROM dbo.fait_sessions AS f
JOIN dbo.dim_abonne    AS a ON a.abonne_key = f.abonne_key
WHERE f.session_id IN ('SES-2503-0198211', 'SES-2505-0230462');

-- 5. La marge
SELECT COUNT(*)                                        AS sessions_avec_marge,   -- 399 821
       CAST(SUM(montant_ht_eur)       AS DECIMAL(12,0)) AS ca_ht,                -- 5 233 862
       CAST(SUM(cout_energie_ht_eur)  AS DECIMAL(12,0)) AS cout_energie,         -- 755 849
       CAST(SUM(marge_energie_ht_eur) AS DECIMAL(12,0)) AS marge_energie         -- 4 478 013
FROM dbo.fait_sessions
WHERE marge_energie_ht_eur IS NOT NULL;

-- 6. Pourquoi certaines marges sont vides
SELECT
    SUM(CASE WHEN montant_ttc_eur IS NULL THEN 1 ELSE 0 END)                                   AS montant_vide,      -- 1 527
    SUM(CASE WHEN montant_ttc_eur IS NOT NULL AND cout_energie_ht_eur IS NULL THEN 1 ELSE 0 END) AS prix_spot_manquant -- 1 648
FROM dbo.fait_sessions;

-- 7. La marge par offre, au kWh
SELECT o.code_offre,
       COUNT(*)                                                         AS sessions,
       CAST(SUM(f.marge_energie_ht_eur) AS DECIMAL(12,0))               AS marge_eur,
       CAST(SUM(f.marge_energie_ht_eur) / SUM(f.energie_kwh) AS DECIMAL(6,3)) AS marge_par_kwh
FROM dbo.fait_sessions AS f
JOIN dbo.dim_offre     AS o ON o.offre_key = f.offre_key
WHERE f.marge_energie_ht_eur IS NOT NULL
GROUP BY o.code_offre
ORDER BY marge_par_kwh DESC;   -- SANS_ABONNEMENT 0,495 ; ESSENTIEL 0,433 ; INCONNU 0,350 ; PLUS 0,347 ; PRO_FLOTTE 0,299

-- 8. Les heures à prix négatif : NeoBorne est payée pour acheter son électricité
SELECT COUNT(*)                                          AS sessions,          -- 37 063
       CAST(SUM(energie_kwh) AS DECIMAL(12,0))           AS kwh,               -- 1 146 823
       CAST(-SUM(cout_energie_ht_eur) AS DECIMAL(10,0))  AS euros_recus        -- 36 610
FROM dbo.fait_sessions
WHERE cout_energie_ht_eur < 0;
