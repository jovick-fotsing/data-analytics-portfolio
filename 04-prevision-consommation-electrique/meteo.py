import requests
import pandas as pd

# 8 villes représentatives + poids ≈ population de l'aire urbaine (en millions).
# Le poids fait que Paris "compte" plus que Strasbourg, car on y consomme plus.
villes = {
    "Paris":      {"lat": 48.85, "lon": 2.35,  "poids": 12.5},
    "Lyon":       {"lat": 45.76, "lon": 4.84,  "poids": 2.3},
    "Marseille":  {"lat": 43.30, "lon": 5.37,  "poids": 1.9},
    "Toulouse":   {"lat": 43.60, "lon": 1.44,  "poids": 1.5},
    "Lille":      {"lat": 50.63, "lon": 3.06,  "poids": 1.5},
    "Bordeaux":   {"lat": 44.84, "lon": -0.58, "poids": 1.4},
    "Nantes":     {"lat": 47.22, "lon": -1.55, "poids": 1.0},
    "Strasbourg": {"lat": 48.57, "lon": 7.75,  "poids": 0.85},
}

url = "https://archive-api.open-meteo.com/v1/archive"
frames = []

# --- La boucle : un appel API par ville ---
for nom, info in villes.items():
    params = {
        "latitude": info["lat"],
        "longitude": info["lon"],
        "start_date": "2022-01-01",
        "end_date": "2025-12-31",
        "daily": "temperature_2m_mean",   # température moyenne du jour
        "timezone": "Europe/Paris",
    }
    print(f"Téléchargement météo : {nom}...")
    r = requests.get(url, params=params, timeout=60)
    r.raise_for_status()
    d = r.json()["daily"]                  # on récupère le bloc "daily" du JSON
    tmp = pd.DataFrame({"date": d["time"], "temp": d["temperature_2m_mean"]})
    tmp["poids"] = info["poids"]
    frames.append(tmp)

# On empile les 8 villes dans un seul tableau
meteo = pd.concat(frames, ignore_index=True)
meteo["date"] = pd.to_datetime(meteo["date"])

# --- Moyenne nationale PONDÉRÉE, jour par jour ---
# formule : somme(temp × poids) / somme(poids)  pour chaque date
meteo["temp_x_poids"] = meteo["temp"] * meteo["poids"]
agg = meteo.groupby("date").agg(
    somme_pond=("temp_x_poids", "sum"),
    somme_poids=("poids", "sum"),
).reset_index()
agg["temp_moy_france"] = agg["somme_pond"] / agg["somme_poids"]
temp_france = agg[["date", "temp_moy_france"]]

# On sauvegarde ce point de reprise propre
temp_france.to_csv("temp_france_journaliere.csv", index=False)

print("\nNb de jours météo :", len(temp_france))
print(temp_france.head())

# --- Sanity check : le jour le plus froid et le plus chaud ---
print("\nJour le plus FROID :")
print(temp_france.loc[temp_france["temp_moy_france"].idxmin()])
print("\nJour le plus CHAUD :")
print(temp_france.loc[temp_france["temp_moy_france"].idxmax()])