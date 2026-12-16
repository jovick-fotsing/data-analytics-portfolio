/* ============================================================
   WH_Gold - Chapitre 5.2 - Script 1 : créer les tables
   A lancer UNE fois, dans un nouvel éditeur SQL du Warehouse WH_Gold.
   ============================================================ */

/* ---------- Les 5 dimensions ---------- */

-- dim_date : clé lisible (20250615), donc pas d'IDENTITY
CREATE TABLE dbo.dim_date (
    date_key          INT          NOT NULL,
    [date]            DATE         NULL,
    annee             SMALLINT     NULL,
    trimestre         VARCHAR(2)   NULL,
    mois              SMALLINT     NULL,
    nom_mois          VARCHAR(12)  NULL,
    annee_mois        VARCHAR(7)   NULL,
    semaine_iso       SMALLINT     NULL,
    num_jour_semaine  SMALLINT     NULL,
    nom_jour          VARCHAR(10)  NULL,
    est_weekend       BIT          NULL,
    est_ferie         BIT          NULL,
    nom_ferie         VARCHAR(40)  NULL,
    est_jour_ouvre    BIT          NULL
);

CREATE TABLE dbo.dim_point_de_charge (
    point_key             BIGINT IDENTITY,
    point_id              VARCHAR(20)   NOT NULL,
    type_connecteur       VARCHAR(30)   NULL,
    type_courant          VARCHAR(2)    NULL,
    puissance_kw          DECIMAL(6,1)  NULL,
    classe_puissance      VARCHAR(10)   NULL,
    constructeur          VARCHAR(30)   NULL,
    modele                VARCHAR(60)   NULL,
    date_mise_en_service  DATE          NULL,
    station_id            VARCHAR(10)   NULL,
    nom_station           VARCHAR(100)  NULL,
    type_site             VARCHAR(40)   NULL,
    ville                 VARCHAR(60)   NULL,
    code_postal           VARCHAR(5)    NULL,
    departement           VARCHAR(3)    NULL,
    latitude              DECIMAL(9,6)  NULL,
    longitude             DECIMAL(9,6)  NULL
);

-- Une ligne par abonné ET par période d'offre (SCD 2). Pas de nom, d'email ni de téléphone en gold.
CREATE TABLE dbo.dim_abonne (
    abonne_key             BIGINT IDENTITY,
    id_abonne              VARCHAR(20)   NOT NULL,
    id_client              VARCHAR(20)   NULL,
    type_client            VARCHAR(20)   NULL,
    ville                  VARCHAR(60)   NULL,
    code_postal            VARCHAR(5)    NULL,
    vehicule_marque        VARCHAR(40)   NULL,
    vehicule_modele        VARCHAR(60)   NULL,
    vehicule_batterie_kwh  DECIMAL(6,1)  NULL,
    statut                 VARCHAR(10)   NULL,
    date_inscription       DATE          NULL,
    offre                  VARCHAR(20)   NULL,
    date_debut             DATE          NULL,
    date_fin               DATE          NULL,   -- exclue : la version suivante commence ce jour-là
    est_version_courante   BIT           NULL
);

CREATE TABLE dbo.dim_offre (
    offre_key                   BIGINT IDENTITY,
    code_offre                  VARCHAR(20)   NOT NULL,
    libelle                     VARCHAR(50)   NULL,
    abonnement_mensuel_ttc_eur  DECIMAL(6,2)  NULL,
    remise_kwh_pct              DECIMAL(5,2)  NULL,
    frais_session_ttc_eur       DECIMAL(6,2)  NULL
);

CREATE TABLE dbo.dim_panne (
    panne_key      BIGINT IDENTITY,
    code_panne     VARCHAR(10)  NOT NULL,
    libelle_panne  VARCHAR(80)  NULL,
    famille        VARCHAR(30)  NULL
);

/* ---------- Les 2 faits ---------- */

CREATE TABLE dbo.fait_sessions (
    session_id                VARCHAR(20)    NOT NULL,
    date_key                  INT            NOT NULL,
    point_key                 BIGINT         NOT NULL,
    abonne_key                BIGINT         NOT NULL,
    offre_key                 BIGINT         NOT NULL,
    mode_paiement             VARCHAR(10)    NULL,
    statut                    VARCHAR(20)    NULL,
    code_fin                  VARCHAR(30)    NULL,
    periode_tarifaire         VARCHAR(2)     NULL,   -- HP (6h-22h, heure de Paris) ou HC
    debut_utc                 DATETIME2(0)   NULL,
    energie_kwh               DECIMAL(9,3)   NULL,
    montant_ttc_eur           DECIMAL(10,2)  NULL,
    montant_ht_eur            DECIMAL(12,4)  NULL,
    duree_min                 DECIMAL(8,1)   NULL,
    cout_energie_ht_eur       DECIMAL(12,4)  NULL,   -- vide si le prix spot de l'heure manque
    marge_energie_ht_eur      DECIMAL(12,4)  NULL,
    version_abonne_approchee  BIT            NULL    -- 1 = session hors des dates d'abonnement
);

CREATE TABLE dbo.fait_maintenance (
    intervention_id    VARCHAR(20)    NOT NULL,
    date_key           INT            NOT NULL,   -- jour d'ouverture, heure de Paris
    point_key          BIGINT         NOT NULL,
    panne_key          BIGINT         NOT NULL,
    type_intervention  VARCHAR(20)    NULL,
    prestataire        VARCHAR(40)    NULL,
    est_cloturee       BIT            NULL,
    cout_eur           DECIMAL(10,2)  NULL,
    duree_h            DECIMAL(10,2)  NULL,
    nb_pieces          INT            NULL
);

/* ---------- Les membres "inconnu" : insérés une seule fois ---------- */
-- IDENTITY_INSERT : une seule table à la fois, et la liste des colonnes est obligatoire.

INSERT INTO dbo.dim_date (date_key, nom_mois, nom_jour) VALUES (-1, 'Inconnu', 'Inconnu');

SET IDENTITY_INSERT dbo.dim_point_de_charge ON;
INSERT INTO dbo.dim_point_de_charge (point_key, point_id, nom_station, type_site, ville)
VALUES (-1, 'INCONNU', 'Inconnue', 'Inconnu', 'Inconnue');
SET IDENTITY_INSERT dbo.dim_point_de_charge OFF;

SET IDENTITY_INSERT dbo.dim_abonne ON;
INSERT INTO dbo.dim_abonne (abonne_key, id_abonne, id_client, type_client, offre)
VALUES (-1, 'SANS_ABONNEMENT', 'SANS_ABONNEMENT', 'Carte bancaire',          'SANS_ABONNEMENT'),
       (-2, 'BADGE_INCONNU',   'BADGE_INCONNU',   'Badge non reconnu',       'INCONNU');
SET IDENTITY_INSERT dbo.dim_abonne OFF;

SET IDENTITY_INSERT dbo.dim_offre ON;
INSERT INTO dbo.dim_offre (offre_key, code_offre, libelle)
VALUES (-1, 'INCONNU', 'Offre inconnue');
SET IDENTITY_INSERT dbo.dim_offre OFF;

SET IDENTITY_INSERT dbo.dim_panne ON;
INSERT INTO dbo.dim_panne (panne_key, code_panne, libelle_panne, famille)
VALUES (-1, 'INCONNU', 'Panne inconnue', 'Inconnue');
SET IDENTITY_INSERT dbo.dim_panne OFF;
