import pandas as pd
import matplotlib.pyplot as plt

# On recharge nos deux tables propres (nos points de reprise)
conso = pd.read_csv("conso_journaliere.csv", parse_dates=["date"])
temp  = pd.read_csv("temp_france_journaliere.csv", parse_dates=["date"])
print("Jours conso :", len(conso), "| Jours météo :", len(temp))

# --- La fusion sur la date ---
# how="inner" : on ne garde que les dates présentes dans LES DEUX tables.
# Le jour météo orphelin (2022-01-01) disparaît automatiquement.
df = pd.merge(conso, temp, on="date", how="inner")
print("Jours après fusion :", len(df))

# --- La corrélation température / consommation ---
# proche de -1 => quand la température baisse, la conso monte fortement
corr = df["temp_moy_france"].corr(df["consommation"])
print(f"\nCorrélation température / consommation : {corr:.2f}")

# --- Le nuage de points : LA révélation ---
plt.figure(figsize=(9, 6))
plt.scatter(df["temp_moy_france"], df["consommation"], s=8, alpha=0.4)
plt.xlabel("Température moyenne France (°C)")
plt.ylabel("Consommation moyenne journalière (MW)")
plt.title("Thermosensibilité : consommation vs température")
plt.grid(True, alpha=0.3)
plt.savefig("thermosensibilite.png", dpi=120, bbox_inches="tight")  # pour mon portfolio
plt.show()

# --- Feature engineering : extraire le jour de la semaine ---
# 0 = lundi, 1 = mardi, ..., 6 = dimanche
df["jour_semaine"] = df["date"].dt.dayofweek
noms_jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]

# Conso moyenne pour chaque jour de la semaine
conso_par_jour = df.groupby("jour_semaine")["consommation"].mean()
print("--- Consommation moyenne par jour de la semaine ---")
for i, val in conso_par_jour.items():
    print(f"{noms_jours[i]:10s} : {val:,.0f} MW")

# Comparaison synthétique : Semaine vs Week-end
df["type_jour"] = df["jour_semaine"].apply(lambda x: "Week-end" if x >= 5 else "Semaine")
moyennes = df.groupby("type_jour")["consommation"].mean()
ecart_pct = (moyennes["Semaine"] - moyennes["Week-end"]) / moyennes["Week-end"] * 100
print("\n--- Semaine vs Week-end ---")
print(moyennes.round(0))
print(f"La semaine consomme {ecart_pct:.1f} % de plus que le week-end.")

# --- Contrôle de rigueur : la météo est-elle comparable ? ---
# Si les week-ends étaient plus chauds, l'écart viendrait du climat, pas du calendrier.
print("\n--- Température moyenne : Semaine vs Week-end ---")
print(df.groupby("type_jour")["temp_moy_france"].mean().round(1))

# --- Visualisation ---
plt.figure(figsize=(9, 5))
plt.bar(noms_jours, conso_par_jour.values, color="#C2884A")  # cuivre, ta charte
plt.ylabel("Consommation moyenne (MW)")
plt.title("Consommation moyenne par jour de la semaine")
plt.grid(axis="y", alpha=0.3)
plt.savefig("effet_jour_semaine.png", dpi=120, bbox_inches="tight")
plt.show()

import holidays

# Les jours fériés français sur notre période
feries_fr = holidays.France(years=range(2022, 2026))

# Nouvelle colonne : ce jour est-il férié ? (True / False)
df["est_ferie"] = df["date"].dt.date.apply(lambda d: d in feries_fr)

# On compare, en semaine uniquement, les fériés vs non-fériés
# (pour ne pas mélanger avec l'effet week-end déjà connu)
semaine = df[df["jour_semaine"] < 5]
comparaison = semaine.groupby("est_ferie")["consommation"].mean()
print("--- En semaine : jour normal vs jour férié ---")
print(comparaison.round(0))

ecart = (comparaison[True] - comparaison[False]) / comparaison[False] * 100
print(f"\nUn jour férié consomme {ecart:.1f} % par rapport à un jour de semaine normal.")

# Combien de jours fériés dans nos données ?
print("\nNb de jours fériés :", df["est_ferie"].sum())

# ================= PHASE 5 : PRÉPARATION DU MODÈLE =================

# --- Nos variables explicatives (features) ---
# 1. La température (le moteur n°1)
# 2. Le jour de la semaine (0=lundi ... 6=dimanche)
# 3. Jour creux ? (week-end OU férié) -> un seul indicateur synthétique
# --- Variables calendaires enrichies ---
df["est_weekend"] = (df["jour_semaine"] >= 5).astype(int)
df["est_ferie_int"] = df["est_ferie"].astype(int)

# Veille et lendemain de férié (capte les "ponts")
dates_feries = set(df.loc[df["est_ferie"], "date"])
df["veille_ferie"] = df["date"].apply(lambda d: (d + pd.Timedelta(days=1)) in dates_feries).astype(int)
df["lendemain_ferie"] = df["date"].apply(lambda d: (d - pd.Timedelta(days=1)) in dates_feries).astype(int)
# 4. Le mois (capte la saisonnalité résiduelle : durée du jour, habitudes)
df["mois"] = df["date"].dt.month

# --- Découpage temporel : entraînement (2022-2024) vs test (2025) ---
train = df[df["date"] < "2025-01-01"].copy()
test  = df[df["date"] >= "2025-01-01"].copy()

print("Jours d'entraînement (2022-2024) :", len(train))
print("Jours de test (2025)            :", len(test))

# Vérif : les périodes ne se chevauchent pas
print("Train :", train["date"].min().date(), "->", train["date"].max().date())
print("Test  :", test["date"].min().date(),  "->", test["date"].max().date())

from sklearn.ensemble import RandomForestRegressor

# --- 1. On choisit les variables explicatives (features) ---
# Ce sont les "indices" qu'on donne au modèle pour deviner la conso.
features = ["temp_moy_france", "jour_semaine", "mois",
            "est_weekend", "est_ferie_int", "veille_ferie", "lendemain_ferie"]
cible = "consommation"   # ce qu'on cherche à prédire

X_train, y_train = train[features], train[cible]
X_test,  y_test  = test[features],  test[cible]

# --- 2. On crée et on entraîne le modèle ---
# n_estimators = nb d'arbres dans la forêt ; random_state = pour un résultat reproductible
modele = RandomForestRegressor(n_estimators=200, random_state=42)
modele.fit(X_train, y_train)   # <-- l'apprentissage se passe ici
print("Modèle entraîné sur", len(X_train), "jours.")

# --- 3. On prédit 2025 (que le modèle n'a JAMAIS vu) ---
test = test.copy()
test["prevision_modele"] = modele.predict(X_test)

# --- 4. Quelles variables ont le plus compté ? ---
importances = pd.Series(modele.feature_importances_, index=features).sort_values(ascending=False)
print("\n--- Importance des variables ---")
for var, imp in importances.items():
    print(f"{var:18s} : {imp*100:.1f} %")

print("\nAperçu des prédictions 2025 :")
print(test[["date", "consommation", "prevision_modele", "prevision_j1"]].head())

import numpy as np

# --- Le MAPE : erreur moyenne en pourcentage ---
def mape(reel, prevu):
    reel, prevu = np.array(reel), np.array(prevu)
    return np.mean(np.abs((reel - prevu) / reel)) * 100

# On calcule sur toute l'année de test 2025
mape_modele = mape(test["consommation"], test["prevision_modele"])
mape_rte    = mape(test["consommation"], test["prevision_j1"])

print("="*45)
print("       DUEL DE PRÉVISION — ANNÉE 2025")
print("="*45)
print(f"  MAPE de MON modèle : {mape_modele:.2f} %")
print(f"  MAPE de RTE (J-1)  : {mape_rte:.2f} %")
print("="*45)

ecart = mape_modele - mape_rte
if ecart > 0:
    print(f"  RTE fait mieux de {ecart:.2f} points. Normal : c'est la référence.")
else:
    print(f"  Tu fais MIEUX que RTE de {-ecart:.2f} points ! 🔥")

# Bonus : l'erreur moyenne en MW (plus parlant en métier)
mae_modele = np.mean(np.abs(test["consommation"] - test["prevision_modele"]))
print(f"\n  En moyenne, Mon modèle se trompe de {mae_modele:,.0f} MW par jour.")

# --- Où sont les plus grosses erreurs ? ---
test = test.copy()
test["erreur_abs"] = np.abs(test["consommation"] - test["prevision_modele"])
test["erreur_pct"] = test["erreur_abs"] / test["consommation"] * 100

print("--- Les 10 jours les moins bien prédits ---")
pires = test.sort_values("erreur_pct", ascending=False).head(10)
print(pires[["date", "consommation", "prevision_modele", "erreur_pct"]].to_string(index=False))

# --- Courbe : réel vs modèle vs RTE sur 2025 ---
plt.figure(figsize=(14, 6))
plt.plot(test["date"], test["consommation"], label="Réel", linewidth=1.5, color="black")
plt.plot(test["date"], test["prevision_modele"], label="Mon modèle", alpha=0.7, color="#C2884A")
plt.plot(test["date"], test["prevision_j1"], label="RTE (J-1)", alpha=0.7, color="#4A90C2")
plt.xlabel("Date"); plt.ylabel("Consommation (MW)")
plt.title("Prévision de consommation 2025 : Réel vs Mon modèle vs RTE")
plt.legend(); plt.grid(True, alpha=0.3)
plt.savefig("previsions_2025.png", dpi=120, bbox_inches="tight")
plt.show()
# ================= EXPORT POUR POWER BI =================

# 1. On repart de df (2022-2025, toute la conso réelle + météo + calendrier)
export = df.copy()

# 2. On y greffe les prévisions (qui n'existent que sur 2025, le test)
#    On récupère date + les deux prévisions depuis 'test'
previsions = test[["date", "prevision_modele"]].copy()
export = export.merge(previsions, on="date", how="left")
# (prevision_j1 de RTE est déjà dans df depuis le début)

# 3. On calcule l'écart de MON modèle vs le réel (utile pour la page Prévision)
export["ecart_modele_mw"] = export["prevision_modele"] - export["consommation"]
export["ecart_modele_pct"] = export["ecart_modele_mw"] / export["consommation"] * 100

# 4. On ajoute des colonnes calendaires lisibles pour Power BI
export["annee"] = export["date"].dt.year
export["mois_nom"] = export["date"].dt.month
export["nom_jour"] = export["date"].dt.dayofweek.map(
    {0:"Lundi",1:"Mardi",2:"Mercredi",3:"Jeudi",4:"Vendredi",5:"Samedi",6:"Dimanche"})

# 5. On sélectionne et on renomme proprement les colonnes utiles
colonnes = {
    "date": "Date", "annee": "Annee", "mois_nom": "Mois", "nom_jour": "Jour",
    "consommation": "Consommation_MW",
    "prevision_j1": "Prevision_RTE_MW",
    "prevision_modele": "Prevision_Modele_MW",
    "ecart_modele_mw": "Ecart_Modele_MW",
    "temp_moy_france": "Temperature_C",
    "est_weekend": "Est_Weekend", "est_ferie_int": "Est_Ferie",
}
export = export[list(colonnes.keys())].rename(columns=colonnes)

# 6. Sauvegarde
export.to_csv("dashboard_data.csv", index=False)
print("'dashboard_data.csv' sauvegardé —", len(export), "lignes,", len(export.columns), "colonnes")
print(export.head())
print("\nColonnes :", list(export.columns))

# ============ VALORISATION : COÛT DE DÉSÉQUILIBRE (€) ============

# --- Hypothèses illustratives (ajustables) ---
PRIX_DESEQUILIBRE = 50    # €/MWh : coût moyen d'un écart de prévision
PART_MARCHE = 0.05        # 5 % : un fournisseur de taille moyenne
HEURES = 24               # MW moyen -> MWh sur la journée

# --- Baseline naïf : "comme il y a 7 jours" (respecte le cycle hebdo) ---
base = df[["date", "consommation", "prevision_j1"]].sort_values("date").reset_index(drop=True)
base["prevision_naive"] = base["consommation"].shift(7)
base = base.merge(test[["date", "prevision_modele"]], on="date", how="left")

# On se place sur 2025, là où les 3 prévisions existent
val = base[base["date"] >= "2025-01-01"].dropna(
    subset=["prevision_naive", "prevision_modele", "prevision_j1"]
).copy()

def cout(reel, prevu):
    erreur_mwh = (reel - prevu).abs() * HEURES          # énergie mal prévue
    return (erreur_mwh * PRIX_DESEQUILIBRE * PART_MARCHE).sum()  # en €

def mape(reel, prevu):
    return ((reel - prevu).abs() / reel).mean() * 100

c_naif   = cout(val["consommation"], val["prevision_naive"])
c_modele = cout(val["consommation"], val["prevision_modele"])
c_rte    = cout(val["consommation"], val["prevision_j1"])

print("="*58)
print("  COÛT DE DÉSÉQUILIBRE 2025 — fournisseur ~5% du marché")
print("  Hypothèse : 50 €/MWh")
print("="*58)
print(f"  Prévision naïve (J-7)  | MAPE {mape(val['consommation'],val['prevision_naive']):4.1f} % | {c_naif:12,.0f} €")
print(f"  MON modèle (ML)        | MAPE {mape(val['consommation'],val['prevision_modele']):4.1f} % | {c_modele:12,.0f} €")
print(f"  RTE (référence)        | MAPE {mape(val['consommation'],val['prevision_j1']):4.1f} % | {c_rte:12,.0f} €")
print("-"*58)
print(f"  ÉCONOMIE de mon modèle vs naïf : {c_naif - c_modele:,.0f} € / an")
print(f"  Écart restant vs RTE        : {c_modele - c_rte:,.0f} € / an")

# --- Sauvegarde de la valorisation pour Power BI ---
resume = pd.DataFrame({
    "methode": ["Naif (J-7)", "Modele ML", "RTE"],
    "mape_pct": [
        mape(val["consommation"], val["prevision_naive"]),
        mape(val["consommation"], val["prevision_modele"]),
        mape(val["consommation"], val["prevision_j1"]),
    ],
    "cout_eur": [c_naif, c_modele, c_rte],
})
resume.to_csv("valorisation_couts.csv", index=False)
print("'valorisation_couts.csv' sauvegardé")