"""
07_charger_bigquery.py — Chargement des tables de l'étoile (marts, Parquet) dans BigQuery.

Pour chaque table de data-eau/marts/ :
  1. envoie le fichier Parquet dans le dataset BigQuery (config.GCP_PROJET / config.BQ_DATASET) ;
     la table est remplacée si elle existe déjà (WRITE_TRUNCATE : on recharge, on n'empile pas) ;
  2. vérifie que BigQuery contient exactement le même nombre de lignes que le fichier local ;
  3. note le volume stocké dans data-eau/audit/chargements_bigquery.csv
     (suivi du quota gratuit : 10 Go de stockage sur la durée de vie du compte Sandbox).

Rappel Sandbox : les tables expirent après 60 jours. Il suffit alors de relancer ce script.

Prérequis (une seule fois) :
    python -m pip install google-cloud-bigquery
    gcloud auth application-default login
    gcloud auth application-default set-quota-project p07-qualite-eau

Usage (depuis le dossier 07-qualite-eau-potable) :
    python src/07_charger_bigquery.py
    python src/07_charger_bigquery.py --tables dim_date fait_prelevement
"""

import argparse
import csv
import sys
from datetime import datetime

import pyarrow.parquet as pq

import config

try:
    from google.cloud import bigquery
except ImportError:
    sys.exit("[ERREUR] Le module google-cloud-bigquery manque : python -m pip install google-cloud-bigquery")

TABLES = ["dim_date", "dim_commune", "dim_reseau", "dim_parametre", "pont_reseau_commune",
          "fait_prelevement", "fait_depassement", "agg_analyses_limite"]
SUIVI = config.DOSSIER_AUDIT / "chargements_bigquery.csv"


def main():
    parser = argparse.ArgumentParser(description="Charge les marts dans BigQuery.")
    parser.add_argument("--tables", nargs="+", default=TABLES, choices=TABLES)
    args = parser.parse_args()

    try:
        client = bigquery.Client(project=config.GCP_PROJET, location=config.BQ_EMPLACEMENT)
        dataset = client.get_dataset(f"{config.GCP_PROJET}.{config.BQ_DATASET}")
    except Exception as erreur:  # message clair plutôt qu'une longue trace
        sys.exit(f"[ERREUR] Connexion à BigQuery impossible : {erreur}\n"
                 "Vérifiez : gcloud auth application-default login, puis le nom du projet dans config.py")
    print(f"Connecté au dataset {dataset.full_dataset_id} (emplacement {dataset.location})\n")

    lignes_suivi, echecs, total_octets = [], [], 0
    for nom in args.tables:
        chemin = config.DOSSIER_MARTS / f"{nom}.parquet"
        if not chemin.exists():
            sys.exit(f"[ERREUR] {chemin} introuvable : lancez d'abord 05_marts.py")
        lignes_locales = pq.ParquetFile(chemin).metadata.num_rows

        options = bigquery.LoadJobConfig(source_format=bigquery.SourceFormat.PARQUET,
                                         write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE)
        destination = f"{config.GCP_PROJET}.{config.BQ_DATASET}.{nom}"
        with open(chemin, "rb") as fichier:
            travail = client.load_table_from_file(fichier, destination, job_config=options)
        travail.result()  # attend la fin du chargement (lève une erreur en cas d'échec)

        table = client.get_table(destination)
        identique = table.num_rows == lignes_locales
        total_octets += table.num_bytes
        statut = "OK    " if identique else "ÉCART "
        if not identique:
            echecs.append(nom)
        print(f"[{statut}] {nom:<22} local {lignes_locales:>10,} lignes | BigQuery {table.num_rows:>10,} lignes | "
              f"{table.num_bytes / 1e6:>7.1f} Mo")
        lignes_suivi.append({"date": datetime.now().strftime("%Y-%m-%d %H:%M"), "table": nom,
                             "lignes": table.num_rows, "octets": table.num_bytes,
                             "expiration": table.expires.strftime("%Y-%m-%d") if table.expires else ""})

    print(f"\nVolume stocké pour ces tables : {total_octets / 1e6:,.1f} Mo "
          f"({total_octets / (10 * 1024 ** 3):.2%} du quota de 10 Go)")
    expirations = sorted({l["expiration"] for l in lignes_suivi if l["expiration"]})
    if expirations:
        print(f"Expiration automatique (Sandbox) : {expirations[0]} — relancer ce script avant cette date si besoin")

    nouveau = not SUIVI.exists()
    with open(SUIVI, "a", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(lignes_suivi[0].keys()), delimiter=";")
        if nouveau:
            ecrivain.writeheader()
        ecrivain.writerows(lignes_suivi)
    print(f"Suivi des chargements : {SUIVI}")
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    main()
