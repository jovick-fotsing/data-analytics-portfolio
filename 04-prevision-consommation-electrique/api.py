import requests      # pour appeler l'API
import io            # pour lire la réponse comme un fichier
import pandas as pd  # pour manipuler la donnée en tableau

# --- L'adresse de l'endpoint "exports" (téléchargement en masse) ---
url = "https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets/eco2mix-national-cons-def/exports/csv"

# --- Les paramètres de notre demande ---
params = {
    # on ne prend que les colonnes utiles (noms TECHNIQUES)
    "select": "date_heure,date,heure,consommation,prevision_j1",
    # on filtre sur 4 années complètes
    "where": "date_heure >= '2022-01-01' AND date_heure < '2026-01-01'",
    "use_labels": "false",   # garder les noms techniques, pas les libellés humains
    "delimiter": ";",        # le CSV d'ODRÉ sépare les colonnes par des ;
}

# --- On appelle l'API ---
print("Téléchargement en cours...")
r = requests.get(url, params=params, timeout=180)
r.raise_for_status()   # lève une erreur si l'appel a échoué

# --- On transforme la réponse en tableau pandas ---
df = pd.read_csv(io.StringIO(r.text), sep=";")

# --- On regarde ce qu'on a récupéré ---
print("Nombre de lignes :", len(df))
print("Colonnes :", list(df.columns))
print(df.head())          # les 5 premières lignes
print(df.tail())          # les 5 dernières

# 1. Vue d'ensemble : types de colonnes et nb de valeurs non-nulles
df.info()

# 2. Combien de valeurs manquantes par colonne ?
print("\n--- Valeurs manquantes par colonne ---")
print(df.isnull().sum())

# 3. Statistiques de la consommation (pour repérer les valeurs aberrantes)
print("\n--- Stats consommation (MW) ---")
print(df['consommation'].describe())

# 4. Sur quelle période s'étend vraiment la donnée ?
print("\n--- Période couverte ---")
print("Du", df['date'].min(), "au", df['date'].max())

# 5. A-t-on des lignes en double ?
print("\n--- Doublons ---")
print("Nb de lignes en double :", df.duplicated().sum())

# On s'assure que 'date' est un vrai type date (pas du texte)
df['date'] = pd.to_datetime(df['date'])

# --- Agrégation au jour ---
# consommation : moyenne du jour en MW (les NaN sont ignorés)
# prevision_j1 : moyenne du jour
# nb_releves   : combien de relevés de conso réels dans la journée
#                -> sert à détecter les jours incomplets
daily = df.groupby('date').agg(
    consommation=('consommation', 'mean'),
    prevision_j1=('prevision_j1', 'mean'),
    nb_releves=('consommation', 'count')   # count ignore les NaN
).reset_index()

print("Nb de jours :", len(daily))
print(daily.head())
print(daily.tail())

# Combien de relevés par jour en temps normal ?
print("\n--- Relevés/jour les plus fréquents ---")
print(daily['nb_releves'].value_counts().head())

# Les jours clairement incomplets (peu de relevés)
print("\n--- Jours incomplets à surveiller ---")
print(daily[daily['nb_releves'] < 40])

# On s'assure que 'date' est un vrai type date (pas du texte)
df['date'] = pd.to_datetime(df['date'])

# --- Agrégation au jour ---
# consommation : moyenne du jour en MW (les NaN sont ignorés)
# prevision_j1 : moyenne du jour
# nb_releves   : combien de relevés de conso réels dans la journée
#                -> sert à détecter les jours incomplets
daily = df.groupby('date').agg(
    consommation=('consommation', 'mean'),
    prevision_j1=('prevision_j1', 'mean'),
    nb_releves=('consommation', 'count')   # count ignore les NaN
).reset_index()

print("Nb de jours :", len(daily))
print(daily.head())
print(daily.tail())

# Combien de relevés par jour en temps normal ?
print("\n--- Relevés/jour les plus fréquents ---")
print(daily['nb_releves'].value_counts().head())

# Les jours clairement incomplets (peu de relevés)
print("\n--- Jours incomplets à surveiller ---")
print(daily[daily['nb_releves'] < 40])

# On ne garde que les jours COMPLETS (48 relevés de conso réelle)
# -> règle claire, reproductible, qui vire tout jour tronqué
avant = len(daily)
daily = daily[daily['nb_releves'] == 48].reset_index(drop=True)
apres = len(daily)
print(f"Jours supprimés : {avant - apres}  ->  il reste {apres} jours")

# Vérif : la période est-elle maintenant bien bornée à 2025 ?
print("Du", daily['date'].min().date(), "au", daily['date'].max().date())

# On sauvegarde cette table propre dans un fichier CSV
daily.to_csv("conso_journaliere.csv", index=False)
print("Fichier 'conso_journaliere.csv' sauvegardé !")