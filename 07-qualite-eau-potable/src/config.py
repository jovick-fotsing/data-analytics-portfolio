"""
Réglages communs du projet 07 — qualité de l'eau du robinet.

Tous les scripts lisent leurs chemins, années et paramètres ici.
Rien n'est écrit en dur ailleurs dans le code : pour changer d'année ou de dossier,
on modifie ce fichier (ou la variable d'environnement DATA_EAU), et c'est tout.
"""

import os
from pathlib import Path

# --- Dossiers de données (hors dépôt Git) ----------------------------------
# Par défaut : C:\Users\<vous>\Dev\data-eau
# Pour utiliser un autre dossier sans toucher au code :
#   PowerShell : $env:DATA_EAU = "D:\mes-donnees\data-eau"
RACINE_DONNEES = Path(os.environ.get("DATA_EAU", Path.home() / "Dev" / "data-eau"))

DOSSIER_RAW = RACINE_DONNEES / "raw"          # fichiers d'origine, jamais modifiés
DOSSIER_ZIP = DOSSIER_RAW / "zip"             # archives téléchargées
DOSSIER_STAGING = RACINE_DONNEES / "staging"  # tables nettoyées (Parquet)
DOSSIER_MARTS = RACINE_DONNEES / "marts"      # tables de l'étoile (Parquet)
DOSSIER_AUDIT = RACINE_DONNEES / "audit"      # rapports de contrôle
DOSSIER_INSEE = RACINE_DONNEES / "ref" / "insee"
FICHIER_INSEE_COMMUNES = DOSSIER_INSEE / "donnees_communes.csv"   # populations de référence 2023
DOSSIER_QUARANTAINE = DOSSIER_AUDIT / "quarantaine"               # lignes mises de côté, jamais supprimées

MANIFESTE_TELECHARGEMENTS = DOSSIER_RAW / "manifeste_telechargements.csv"

# --- Source des données -----------------------------------------------------
# Jeu de données « Résultats du contrôle sanitaire de l'eau distribuée commune par commune »
# (ministère chargé de la Santé, Licence Ouverte 2.0)
DATASET_ID = "5cf8d9ed8b4c4110294c841d"
API_DATASET = f"https://www.data.gouv.fr/api/1/datasets/{DATASET_ID}/"

# Version « par département » : fichiers plus petits, traités un par un (moins de mémoire)
MODELE_NOM_RESSOURCE = "dis-{annee}-dept.zip"

# --- Périmètre --------------------------------------------------------------
ANNEES = [2023, 2024, 2025]

# Portefeuille simulé d'AquaNova (exploitant fictif) : codes région INSEE
REGIONS_PORTEFEUILLE = {
    "76": "Occitanie",
    "75": "Nouvelle-Aquitaine",
    "84": "Auvergne-Rhône-Alpes",
}

# --- Règles du dictionnaire des KPI (docs/fonctionnel/03-dictionnaire-kpi.md) ---
MIN_PRELEVEMENTS_SCORE = 12          # en dessous : « données insuffisantes »
POIDS_SCORE = {                      # total = 100 — décision D11 du 31/12/2026 (docs/fonctionnel/07-registre-decisions.md)
    "gravite_sanitaire": 45,         # avant : 40
    "population": 33,                # avant : 30
    "repetition": 22,                # avant : 20
    "fonctionnement": 0,             # avant : 10 — retiré (H5 + analyse de sensibilité)
}
SEUIL_ALERTE_MOIS = 3                # alerte sanitaire si >= 3 mois avec dépassement de limite
CODES_NON_CONFORMES_CHIMIQUE = ["N", "D"]   # D (conforme sous dérogation) compté non conforme : décision du 29/12/2026
MOIS_ETE = [6, 7, 8, 9]              # hypothèse H4
MOIS_HIVER = [12, 1, 2, 3]

# --- BigQuery ---------------------------------------------------------------
GCP_PROJET = "p07-qualite-eau"
BQ_DATASET = "eau_marts"
BQ_EMPLACEMENT = "EU"
