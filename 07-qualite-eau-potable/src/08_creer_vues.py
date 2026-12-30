"""
08_creer_vues.py — Crée (ou recrée) les vues SQL des indicateurs dans BigQuery, puis les contrôle.

Les requêtes sont rangées dans src/sql/*.sql (versionnées dans Git). Les valeurs entre accolades
({projet}, {poids_population}…) sont remplies avec config.py : une seule source pour les règles.

Rappel Sandbox : les vues expirent aussi après 60 jours. Il suffit de relancer ce script.

Contrôle « par deux chemins » : le nombre de prélèvements par année calculé en SQL dans BigQuery
doit être identique à celui calculé en Python sur les fichiers Parquet locaux.

Usage (depuis le dossier 07-qualite-eau-potable) :
    python src/08_creer_vues.py
"""

import sys
from pathlib import Path

import pandas as pd

import config

try:
    from google.cloud import bigquery
except ImportError:
    sys.exit("[ERREUR] Le module google-cloud-bigquery manque : python -m pip install google-cloud-bigquery")

DOSSIER_SQL = Path(__file__).parent / "sql"
PARAMETRES = {
    "projet": config.GCP_PROJET,
    "dataset": config.BQ_DATASET,
    "regions_portefeuille": ", ".join(f"'{code}'" for code in config.REGIONS_PORTEFEUILLE),
    "seuil_alerte_mois": config.SEUIL_ALERTE_MOIS,
    **{f"poids_{critere}": poids for critere, poids in config.POIDS_SCORE.items()},
}


def main():
    client = bigquery.Client(project=config.GCP_PROJET, location=config.BQ_EMPLACEMENT)

    print("===== Création des vues =====")
    for fichier in sorted(DOSSIER_SQL.glob("*.sql")):
        requete = fichier.read_text(encoding="utf-8").format(**PARAMETRES)
        client.query(requete).result()
        print(f"  [OK] {fichier.stem}")

    def lire(sql):
        return client.query(sql.format(**PARAMETRES)).to_dataframe(create_bqstorage_client=False)

    print("\n===== Contrôle par deux chemins : prélèvements distincts par année =====")
    sql = lire("SELECT annee, nb_prelevements FROM `{projet}.{dataset}.v_taux_france_annee` ORDER BY annee")
    local = pd.read_parquet(config.DOSSIER_MARTS / "fait_prelevement.parquet", columns=["reference_prel", "date_key"])
    local = local.assign(annee=local["date_key"] // 10000).groupby("annee")["reference_prel"].nunique()
    ecarts = 0
    for _, ligne in sql.iterrows():
        attendu = int(local.get(ligne["annee"], -1))
        identique = int(ligne["nb_prelevements"]) == attendu
        ecarts += not identique
        print(f"  [{'OK' if identique else 'ÉCART'}] {ligne['annee']} : SQL {int(ligne['nb_prelevements']):,} / Python {attendu:,}")

    print("\n===== Premiers résultats =====")
    france = lire("SELECT annee, taux_nc_sanitaire, taux_nc_bacterio, taux_nc_chimique, taux_nc_fonctionnement "
                  "FROM `{projet}.{dataset}.v_taux_france_annee` ORDER BY annee")
    print("France (K4 sanitaire, K2 bactério, K3 chimique, K5 fonctionnement) :")
    for _, l in france.iterrows():
        print(f"  {l['annee']} : K4 {l['taux_nc_sanitaire']:.2%} | K2 {l['taux_nc_bacterio']:.2%} | "
              f"K3 {l['taux_nc_chimique']:.2%} | K5 {l['taux_nc_fonctionnement']:.2%}")

    perimetre = lire("SELECT annee, perimetre, taux_nc_sanitaire, ecart_relatif_vs_reste "
                     "FROM `{projet}.{dataset}.v_taux_perimetre_annee` ORDER BY annee, perimetre")
    print("\nPortefeuille vs reste de la France (K4, K11) :")
    for _, l in perimetre.iterrows():
        ecart = "" if pd.isna(l["ecart_relatif_vs_reste"]) else f" | écart relatif {l['ecart_relatif_vs_reste']:+.1%}"
        print(f"  {l['annee']} {l['perimetre']:<20} K4 {l['taux_nc_sanitaire']:.2%}{ecart}")

    alertes = lire("SELECT COUNTIF(alerte_sanitaire) AS n, COUNTIF(alerte_sanitaire AND dans_portefeuille) AS n_pf "
                   "FROM `{projet}.{dataset}.v_indicateurs_reseau`")
    print(f"\nRéseaux en alerte sanitaire (≥ {config.SEUIL_ALERTE_MOIS} mois avec dépassement) : "
          f"{int(alertes['n'][0]):,} en France, dont {int(alertes['n_pf'][0]):,} dans le portefeuille")

    top = lire("SELECT rang, cd_reseau, nom_reseau, region_nom, ROUND(population_desservie) AS population, "
               "ROUND(taux_nc_sanitaire * 100, 2) AS k4_pct, nb_mois_nc_sanitaire AS k9, score_priorite "
               "FROM `{projet}.{dataset}.v_score_priorite` ORDER BY rang LIMIT 10")
    print("\nTop 10 du score de priorité (portefeuille) :")
    print(top.to_string(index=False))

    sys.exit(1 if ecarts else 0)


if __name__ == "__main__":
    main()
