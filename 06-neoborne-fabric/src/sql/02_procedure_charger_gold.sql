/* ============================================================
   WH_Gold - Chapitre 5.2 - Script 2 : la procédure de chargement
   Recharge toute la couche gold depuis LH_Silver et LH_Bronze.
   Rejouable autant de fois que tu veux : EXEC dbo.charger_gold;
   ============================================================ */
CREATE OR ALTER PROCEDURE dbo.charger_gold
AS
BEGIN
    BEGIN TRY
        BEGIN TRANSACTION;

        /* 1. On vide les faits, puis les dimensions, sauf les membres inconnus (clés négatives) */
        DELETE FROM dbo.fait_sessions;
        DELETE FROM dbo.fait_maintenance;
        DELETE FROM dbo.dim_date            WHERE date_key  > 0;
        DELETE FROM dbo.dim_point_de_charge WHERE point_key > 0;
        DELETE FROM dbo.dim_abonne          WHERE abonne_key > 0;
        DELETE FROM dbo.dim_offre           WHERE offre_key > 0;
        DELETE FROM dbo.dim_panne           WHERE panne_key > 0;

        /* 2. dim_date : le calendrier du chapitre 2.5 (raccourci dans LH_Silver) */
        INSERT INTO dbo.dim_date
        SELECT
            YEAR(CAST(c.[date] AS DATE)) * 10000 + MONTH(CAST(c.[date] AS DATE)) * 100 + DAY(CAST(c.[date] AS DATE)),
            CAST(c.[date] AS DATE),
            CAST(c.annee AS SMALLINT),
            c.trimestre,
            CAST(c.mois AS SMALLINT),
            c.nom_mois,
            c.annee_mois,
            CAST(c.semaine_iso AS SMALLINT),
            CAST(c.num_jour_semaine AS SMALLINT),
            c.nom_jour,
            CAST(c.est_weekend AS BIT),
            CAST(c.est_ferie AS BIT),
            c.nom_ferie,
            CAST(c.est_jour_ouvre AS BIT)
        FROM LH_Silver.dbo.ref_calendrier AS c;

        /* 3. dim_point_de_charge : points (silver) + stations (bronze), aplatis */
        WITH stations AS (
            -- 2 stations sont en double dans le référentiel (même station_id, nom suivi de « (renommée) ») :
            -- on garde une seule ligne par station, la plus récente, et le nom renommé en cas d'égalité
            SELECT *, ROW_NUMBER() OVER (PARTITION BY station_id ORDER BY _date_chargement DESC, nom DESC) AS rang
            FROM LH_Bronze.dbo.bronze_stations
        )
        INSERT INTO dbo.dim_point_de_charge
            (point_id, type_connecteur, type_courant, puissance_kw, classe_puissance, constructeur, modele,
             date_mise_en_service, station_id, nom_station, type_site, ville, code_postal, departement, latitude, longitude)
        SELECT
            p.point_id,
            p.type_connecteur,
            p.type_courant,
            CAST(p.puissance_kw AS DECIMAL(6,1)),
            CASE WHEN p.type_courant = 'AC' THEN 'AC'
                 WHEN p.puissance_kw <= 50  THEN 'DC_50'
                 ELSE 'DC_HPC' END,
            p.constructeur,
            p.modele,
            p.date_mise_en_service,
            p.station_id,
            s.nom,
            s.type_site,
            s.adresse_ville,
            s.adresse_code_postal,
            s.adresse_departement,
            -- 2 stations ont latitude et longitude inversées (elles tombent hors de France) : on les remet dans l'ordre
            CASE WHEN TRY_CAST(s.latitude AS DECIMAL(9,6)) < 30 THEN TRY_CAST(s.longitude AS DECIMAL(9,6))
                 ELSE TRY_CAST(s.latitude AS DECIMAL(9,6)) END,
            CASE WHEN TRY_CAST(s.latitude AS DECIMAL(9,6)) < 30 THEN TRY_CAST(s.latitude AS DECIMAL(9,6))
                 ELSE TRY_CAST(s.longitude AS DECIMAL(9,6)) END
        FROM LH_Silver.dbo.silver_points AS p
        LEFT JOIN stations AS s
               ON s.station_id = p.station_id AND s.rang = 1;

        /* 4. dim_abonne : une ligne par version d'offre (SCD 2 du chapitre 4.4) */
        INSERT INTO dbo.dim_abonne
            (id_abonne, id_client, type_client, ville, code_postal, vehicule_marque, vehicule_modele,
             vehicule_batterie_kwh, statut, date_inscription, offre, date_debut, date_fin, est_version_courante)
        SELECT
            o.id_abonne,
            a.id_client,
            a.type_client,
            a.ville,
            a.code_postal,
            a.vehicule_marque,
            a.vehicule_modele,
            CAST(a.vehicule_batterie_kwh AS DECIMAL(6,1)),
            a.statut,
            a.date_inscription,
            o.offre,
            o.date_debut,
            o.date_fin,
            o.est_courante
        FROM LH_Silver.dbo.silver_abonnes_offres AS o
        JOIN LH_Silver.dbo.silver_abonnes        AS a ON a.id_abonne = o.id_abonne;

        /* 5. dim_offre : le catalogue commercial (bronze, chapitre 2.2) */
        INSERT INTO dbo.dim_offre
            (code_offre, libelle, abonnement_mensuel_ttc_eur, remise_kwh_pct, frais_session_ttc_eur)
        SELECT
            code_offre,
            libelle,
            TRY_CAST(abonnement_mensuel_ttc_eur AS DECIMAL(6,2)),
            TRY_CAST(remise_kwh_pct            AS DECIMAL(5,2)),
            TRY_CAST(frais_session_ttc_eur     AS DECIMAL(6,2))
        FROM LH_Bronze.dbo.bronze_offres;

        /* 6. dim_panne : les codes de panne + une ligne pour l'entretien préventif */
        INSERT INTO dbo.dim_panne (code_panne, libelle_panne, famille)
        SELECT DISTINCT
            m.panne_code,
            m.panne_libelle,
            CASE m.panne_code
                WHEN 'E101' THEN 'Communication'
                WHEN 'E204' THEN 'Electrique'
                WHEN 'E550' THEN 'Electrique'
                WHEN 'E310' THEN 'Paiement'
                WHEN 'E412' THEN 'Materiel'
                WHEN 'E720' THEN 'Materiel'
                WHEN 'E601' THEN 'Vandalisme'
                ELSE 'Autre' END
        FROM LH_Silver.dbo.silver_maintenance AS m
        WHERE m.panne_code IS NOT NULL;

        INSERT INTO dbo.dim_panne (code_panne, libelle_panne, famille)
        VALUES ('PREV', 'Entretien préventif', 'Préventif');

        /* 7. fait_sessions */
        WITH badges AS (                 -- un badge, ou un compte appli, mène à un abonné
            SELECT CAST(b.[value] AS VARCHAR(20)) AS badge_id, a.id_abonne
            FROM LH_Silver.dbo.silver_abonnes AS a
            CROSS APPLY OPENJSON(a.badges) AS b
            UNION ALL
            SELECT 'APP-' + a.id_abonne, a.id_abonne
            FROM LH_Silver.dbo.silver_abonnes AS a
        ),
        versions AS (                    -- chaque session face à chaque version de son abonné
            SELECT s.session_id, d.abonne_key, d.offre,
                   CASE WHEN s.jour < d.date_debut THEN DATEDIFF(DAY, s.jour, d.date_debut)
                        WHEN d.date_fin IS NOT NULL AND s.jour >= d.date_fin THEN DATEDIFF(DAY, d.date_fin, s.jour) + 1
                        ELSE 0 END AS ecart_jours        -- 0 = la session tombe dans la période
            FROM LH_Silver.dbo.silver_sessions AS s
            JOIN badges        AS b ON b.badge_id  = s.badge_id
            JOIN dbo.dim_abonne AS d ON d.id_abonne = b.id_abonne
        ),
        meilleure AS (                   -- on garde la version valable, sinon la plus proche
            SELECT session_id, abonne_key, offre, ecart_jours,
                   ROW_NUMBER() OVER (PARTITION BY session_id ORDER BY ecart_jours, abonne_key) AS rang
            FROM versions
        )
        INSERT INTO dbo.fait_sessions
            (session_id, date_key, point_key, abonne_key, offre_key, mode_paiement, statut, code_fin,
             periode_tarifaire, debut_utc, energie_kwh, montant_ttc_eur, montant_ht_eur, duree_min,
             cout_energie_ht_eur, marge_energie_ht_eur, version_abonne_approchee)
        SELECT
            s.session_id,
            YEAR(s.jour) * 10000 + MONTH(s.jour) * 100 + DAY(s.jour),
            COALESCE(p.point_key, -1),
            CASE WHEN s.mode_paiement = 'CB' THEN -1 ELSE COALESCE(m.abonne_key, -2) END,
            COALESCE(o.offre_key, -1),
            s.mode_paiement,
            s.statut,
            s.code_fin,
            CASE WHEN DATEPART(HOUR, s.debut_paris) >= 6 AND DATEPART(HOUR, s.debut_paris) < 22 THEN 'HP' ELSE 'HC' END,
            s.debut_utc,
            CAST(s.energie_kwh AS DECIMAL(9,3)),
            CAST(s.montant_ttc_eur AS DECIMAL(10,2)),
            CAST(s.montant_ttc_eur / 1.2 AS DECIMAL(12,4)),
            CAST(s.duree_min AS DECIMAL(8,1)),
            CAST(s.energie_kwh * sp.prix_eur_mwh / 1000 AS DECIMAL(12,4)),
            CAST(s.montant_ttc_eur / 1.2 - s.energie_kwh * sp.prix_eur_mwh / 1000 AS DECIMAL(12,4)),
            CASE WHEN m.ecart_jours > 0 THEN 1 ELSE 0 END
        FROM LH_Silver.dbo.silver_sessions AS s
        LEFT JOIN dbo.dim_point_de_charge AS p ON p.point_id = s.point_id
        LEFT JOIN meilleure AS m ON m.session_id = s.session_id AND m.rang = 1
        LEFT JOIN dbo.dim_offre AS o
               ON o.code_offre = CASE WHEN s.mode_paiement = 'CB' THEN 'SANS_ABONNEMENT' ELSE m.offre END
        LEFT JOIN LH_Bronze.dbo.bronze_prix_spot AS sp                       -- le prix de l'heure de début
               ON sp.horodatage_utc = DATEADD(HOUR, DATEDIFF(HOUR, 0, s.debut_utc), 0);

        /* 8. fait_maintenance */
        WITH pieces AS (
            SELECT intervention_id, SUM(quantite) AS nb_pieces
            FROM LH_Silver.dbo.silver_maintenance_pieces
            GROUP BY intervention_id
        ),
        interventions AS (
            SELECT m.*,
                   CAST((m.ouverture_utc AT TIME ZONE 'UTC') AT TIME ZONE 'Romance Standard Time' AS DATE) AS jour_ouverture
            FROM LH_Silver.dbo.silver_maintenance AS m
        )
        INSERT INTO dbo.fait_maintenance
            (intervention_id, date_key, point_key, panne_key, type_intervention, prestataire,
             est_cloturee, cout_eur, duree_h, nb_pieces)
        SELECT
            i.intervention_id,
            YEAR(i.jour_ouverture) * 10000 + MONTH(i.jour_ouverture) * 100 + DAY(i.jour_ouverture),
            COALESCE(p.point_key, -1),
            COALESCE(pa.panne_key, -1),
            i.[type],
            i.prestataire,
            i.est_cloturee,
            CAST(i.cout_eur AS DECIMAL(10,2)),
            CAST(i.duree_h AS DECIMAL(10,2)),
            COALESCE(pc.nb_pieces, 0)
        FROM interventions AS i
        LEFT JOIN dbo.dim_point_de_charge AS p  ON p.point_id    = i.point_id
        LEFT JOIN dbo.dim_panne           AS pa ON pa.code_panne = COALESCE(i.panne_code, 'PREV')
        LEFT JOIN pieces                  AS pc ON pc.intervention_id = i.intervention_id;

        COMMIT TRANSACTION;

        /* 9. Le bilan */
        SELECT 'fait_sessions' AS table_gold, COUNT(*) AS lignes FROM dbo.fait_sessions
        UNION ALL SELECT 'fait_maintenance',    COUNT(*) FROM dbo.fait_maintenance
        UNION ALL SELECT 'dim_date',            COUNT(*) FROM dbo.dim_date
        UNION ALL SELECT 'dim_point_de_charge', COUNT(*) FROM dbo.dim_point_de_charge
        UNION ALL SELECT 'dim_abonne',          COUNT(*) FROM dbo.dim_abonne
        UNION ALL SELECT 'dim_offre',           COUNT(*) FROM dbo.dim_offre
        UNION ALL SELECT 'dim_panne',           COUNT(*) FROM dbo.dim_panne;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;   -- rien n'est à moitié chargé
        THROW;
    END CATCH
END;
