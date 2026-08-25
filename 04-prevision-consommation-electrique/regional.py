import requests
import pandas as pd

# Endpoint "records" (pas "exports") car on veut une AGRÉGATION, pas la donnée brute
url = "https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets/eco2mix-regional-cons-def/records"

params = {
    # on demande à l'API de regrouper par région et de moyenner la conso
    "select": "libelle_region, avg(consommation) as conso_moyenne",
    "where": "date_heure >= '2022-01-01' AND date_heure < '2026-01-01'",
    "group_by": "libelle_region",
    "limit": 20,   # il y a ~12 régions métropolitaines
}

print("Téléchargement conso régionale...")
r = requests.get(url, params=params, timeout=120)
r.raise_for_status()
data = r.json()

# On transforme le résultat JSON en tableau
regions = pd.DataFrame(data["results"])
regions = regions.dropna()                                    # on enlève les régions vides
regions = regions.sort_values("conso_moyenne", ascending=False).reset_index(drop=True)

print(regions)

# Sauvegarde pour Power BI
regions.to_csv("conso_regionale.csv", index=False)
print("\n'conso_regionale.csv' sauvegardé !")