"""
05_marts.py — Modélisation : tables nettoyées (staging) -> modèle en étoile (marts, Parquet).

Tables produites (data-eau/marts/), décrites dans docs/technique/architecture.md :
  fait_prelevement      une ligne = un prélèvement x un réseau, avec les drapeaux de conformité
  fait_depassement      une ligne = une analyse qui dépasse une limite de qualité x un réseau
  agg_analyses_limite   une ligne = un paramètre x une région x un mois (nb analyses, nb dépassements)
  dim_date, dim_reseau, dim_commune, dim_parametre
  pont_reseau_commune   une ligne = une année x un réseau x une commune, avec la part de population

Règles métier appliquées (docs/fonctionnel/03-dictionnaire-kpi.md) :
  - S = « sans objet » (paramètre non mesuré) : ni conforme ni non conforme, exclu des taux ;
  - D = « conforme sous dérogation » : compté NON conforme (décision du 29/12/2026), drapeau séparé gardé ;
  - population d'une commune desservie par plusieurs réseaux : partagée à parts égales ;
  - lignes douteuses : mises en QUARANTAINE (fichier à part), jamais supprimées en silence.

Usage (depuis le dossier 07-qualite-eau-potable) :
    python src/05_marts.py
Rapport : data-eau/audit/marts_<années>.txt
"""

import argparse
import csv
import re
import sys
import time
import unicodedata

import pandas as pd

import config

try:
    import pyarrow  # noqa: F401
except ImportError:
    sys.exit("[ERREUR] Le module pyarrow manque : python -m pip install pyarrow")

STAGING = config.DOSSIER_STAGING
MARTS = config.DOSSIER_MARTS
QUARANTAINE = config.DOSSIER_QUARANTAINE

# Paris, Lyon, Marseille : l'INSEE publie les arrondissements, l'eau utilise parfois la commune entière
ARRONDISSEMENTS = {"75056": r"^751\d{2}$", "69123": r"^6938\d$", "13055": r"^132\d{2}$"}

COLONNES_RESULTAT = ["referenceprel", "cdparametresiseeaux", "valtraduite", "limitequal",
                     "limite_min", "limite_max", "limite_unite", "referenceanl"]


# ---------------------------------------------------------------- outils ----
def ecrire(df, nom):
    MARTS.mkdir(parents=True, exist_ok=True)
    df.to_parquet(MARTS / f"{nom}.parquet", index=False)
    return len(df)


def mettre_en_quarantaine(df, nom, raison):
    if df.empty:
        return 0
    QUARANTAINE.mkdir(parents=True, exist_ok=True)
    df = df.assign(raison_quarantaine=raison)
    df.to_csv(QUARANTAINE / f"{nom}.csv", index=False, sep=";", encoding="utf-8-sig")
    return len(df)


def lire_insee():
    chemin = config.FICHIER_INSEE_COMMUNES
    if not chemin.exists():
        sys.exit(f"[ERREUR] Fichier INSEE introuvable : {chemin}")
    for encodage in ("utf-8-sig", "latin-1"):
        try:
            with open(chemin, encoding=encodage) as f:
                separateur = csv.Sniffer().sniff(f.readline(), delimiters=";,\t").delimiter
            return pd.read_csv(chemin, sep=separateur, dtype=str, encoding=encodage)
        except UnicodeDecodeError:
            continue
    sys.exit(f"[ERREUR] Impossible de lire {chemin}")


# ------------------------------------------------------------ dimensions ----
def construire_dim_commune(noter):
    insee = lire_insee()
    insee.columns = [c.strip() for c in insee.columns]
    col_region_nom = next(c for c in insee.columns if c.lower().startswith("r") and c.upper() != "REG")
    communes = pd.DataFrame({
        "code_insee": insee["COM"].str.strip(),
        "nom_commune": insee["Commune"].str.strip(),
        "departement": insee["DEP"].str.strip(),
        "region_code": insee["REG"].str.strip(),
        "region_nom": insee[col_region_nom].str.strip(),
        "population": pd.to_numeric(insee["PMUN"].str.replace(r"\s", "", regex=True), errors="coerce"),
    })
    ajouts = []
    for code_ville, motif in ARRONDISSEMENTS.items():
        arrondissements = communes[communes["code_insee"].str.match(motif)]
        if len(arrondissements) and code_ville not in set(communes["code_insee"]):
            premiere = arrondissements.iloc[0]
            ajouts.append({"code_insee": code_ville, "nom_commune": premiere["nom_commune"].split(" ")[0],
                           "departement": premiere["departement"], "region_code": premiere["region_code"],
                           "region_nom": premiere["region_nom"], "population": arrondissements["population"].sum()})
    if ajouts:
        communes = pd.concat([communes, pd.DataFrame(ajouts)], ignore_index=True)
    communes["dans_portefeuille"] = communes["region_code"].isin(config.REGIONS_PORTEFEUILLE)
    noter(f"  dim_commune : {len(communes):,} communes INSEE ({len(ajouts)} villes à arrondissements regroupées)")
    return communes


def construire_pont(annees, communes, noter):
    morceaux = []
    for annee in annees:
        udi = pd.read_parquet(STAGING / "com_udi" / f"annee={annee}.parquet", columns=["inseecommune", "cdreseau"])
        couples = udi.dropna().drop_duplicates()
        couples["annee"] = annee
        morceaux.append(couples)
    pont = pd.concat(morceaux, ignore_index=True).rename(columns={"inseecommune": "code_insee", "cdreseau": "cd_reseau"})
    pont["nb_reseaux_commune"] = pont.groupby(["annee", "code_insee"])["cd_reseau"].transform("nunique")
    pont["poids_population"] = 1 / pont["nb_reseaux_commune"]

    inconnues = pont[~pont["code_insee"].isin(communes["code_insee"])]
    mettre_en_quarantaine(inconnues.drop_duplicates("code_insee"), "communes_absentes_insee",
                          "code commune du fichier eau absent du fichier INSEE 2023")
    return pont, inconnues["code_insee"].nunique()


def construire_dim_reseau(pont, communes, plv, noter):
    derniere_annee = pont.groupby("cd_reseau")["annee"].max().rename("annee_ref")
    actuel = pont.merge(derniere_annee, left_on="cd_reseau", right_index=True)
    actuel = actuel[actuel["annee"] == actuel["annee_ref"]]
    actuel = actuel.merge(communes[["code_insee", "population", "region_code", "region_nom"]], on="code_insee", how="left")
    actuel["population_part"] = actuel["population"] * actuel["poids_population"]

    par_region = (actuel.groupby(["cd_reseau", "region_code", "region_nom"], dropna=False)["population_part"]
                  .sum().reset_index().sort_values(["cd_reseau", "population_part"], ascending=[True, False]))
    region_principale = par_region.drop_duplicates("cd_reseau")[["cd_reseau", "region_code", "region_nom"]]
    portefeuille = actuel.groupby("cd_reseau")["region_code"].agg(
        lambda r: bool(r.isin(config.REGIONS_PORTEFEUILLE).any())).rename("dans_portefeuille")

    reseaux = (actuel.groupby("cd_reseau")
               .agg(nb_communes=("code_insee", "nunique"), population_desservie=("population_part", "sum"))
               .join(portefeuille).reset_index()
               .merge(region_principale, on="cd_reseau", how="left"))

    noms = plv.dropna(subset=["cdreseau"]).sort_values("annee").drop_duplicates("cdreseau", keep="last")
    absents = sorted(set(noms["cdreseau"]) - set(reseaux["cd_reseau"]))
    if absents:
        ajout = pd.DataFrame({"cd_reseau": absents, "nb_communes": 0, "population_desservie": 0.0, "dans_portefeuille": False})
        reseaux = pd.concat([reseaux, ajout], ignore_index=True)

    # Région inconnue (réseau absent du lien réseau-commune, ou communes absentes de l'INSEE) :
    # on la déduit du département gestionnaire de ses prélèvements
    dep_region = communes.drop_duplicates("departement").set_index("departement")[["region_code", "region_nom"]]
    dept_reseau = noms.set_index("cdreseau")["cddept"].str.lstrip("0").str.zfill(2)
    sans_region = reseaux["region_code"].isna() & reseaux["cd_reseau"].isin(dept_reseau.index)
    deduite = dep_region.reindex(dept_reseau.reindex(reseaux.loc[sans_region, "cd_reseau"]).values)
    reseaux.loc[sans_region, "region_code"] = deduite["region_code"].values
    reseaux.loc[sans_region, "region_nom"] = deduite["region_nom"].values
    reseaux["region_deduite_du_departement"] = sans_region
    reseaux.loc[sans_region, "dans_portefeuille"] = reseaux.loc[sans_region, "region_code"].isin(config.REGIONS_PORTEFEUILLE)

    reseaux["present_lien_commune"] = ~reseaux["cd_reseau"].isin(absents)
    nb_prel = plv.groupby("cdreseau")["referenceprel"].nunique().rename("nb_prelevements")
    reseaux = reseaux.merge(nb_prel, left_on="cd_reseau", right_index=True, how="left")
    reseaux["nb_prelevements"] = reseaux["nb_prelevements"].fillna(0).astype(int)
    reseaux["donnees_suffisantes"] = reseaux["nb_prelevements"] >= config.MIN_PRELEVEMENTS_SCORE
    noms_udi = pd.concat([pd.read_parquet(f, columns=["cdreseau", "nomreseau"]) for f in sorted((STAGING / "com_udi").glob("*.parquet"))])
    noms_udi = noms_udi.dropna().drop_duplicates("cdreseau", keep="last").rename(columns={"cdreseau": "cd_reseau", "nomreseau": "nom_reseau"})
    reseaux = reseaux.merge(noms_udi, on="cd_reseau", how="left")
    noter(f"  dim_reseau : {len(reseaux):,} réseaux ; {len(absents):,} contrôlés mais absents du lien réseau-commune ; "
          f"{int(reseaux['dans_portefeuille'].sum()):,} dans le portefeuille ; "
          f"{int(sans_region.sum()):,} dont la région est déduite du département ; "
          f"{int(reseaux['region_code'].isna().sum()):,} sans région")
    return reseaux


def sans_accents(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte) if unicodedata.category(c) != "Mn")


MOTS_MICROBIO = ("ESCHERICHIA", "COLIFORM", "ENTEROCOQ", "BACT", "COLIPHAGE", "SALMONELL", "PSEUDOMONAS",
                 "STAPHYLOCOQ", "CAMPYLOBACTER", "GIARDIA", "CRYPTO SP", "OOCYSTES", "LEGIONEL", "CYANOBACT")


def famille_parametre(libelle, unite, limite):
    """Classement en familles (hypothèse H2). Règles relues à la main (audit/parametres_familles.csv).
    Version 2 (29/12/2026) : comparaison sans accents ; microbiologie reconnue par mots entiers,
    plus par le fragment « COLI » (qui classait à tort Fluopicolide et Picolinafen) ; radioactivité séparée."""
    lib = sans_accents((libelle or "").upper())
    unite = (unite or "").lower().replace(" ", "")
    if "bq/l" in unite or lib.startswith("ACTIVITE "):
        return "Radioactivité"
    if unite.startswith("n/(") or unite.startswith("npp/") or any(m in lib for m in MOTS_MICROBIO):
        return "Microbiologie"
    if "PFAS" in lib or "PERFLUORO" in lib or "FLUOROTELOMER" in lib:
        return "PFAS"
    if lib.startswith("NITRATE") or lib.startswith("NITRITE"):
        return "Nitrates et nitrites"
    if any(m in lib for m in ("BENZO(", "HYDROCARB", "FLUORANTH", "INDENO(", "PYRENE")):
        return "Hydrocarbures (HAP)"
    if any(m in lib for m in ("BROMATE", "CHLORITE", "TRIHALOM", "HALOACET", "CHLORATE")):
        return "Sous-produits de désinfection"
    if any(m in lib for m in ("CHLORURE DE VINYL", "TRICHLOROETH", "TETRACHLOROETH", "BENZENE",
                              "DICHLOROETHANE", "ACRYLAMIDE", "EPICHLOR", "HEXACHLOROBUTADIENE")):
        return "Solvants et composés organiques"
    if any(m in lib for m in ("ARSENIC", "PLOMB", "NICKEL", "CADMIUM", "CHROME", "MERCURE", "ANTIMOINE",
                              "SELENIUM", "CUIVRE", "BORE", "URANIUM", "BARYUM")):
        return "Métaux et métalloïdes"
    if "PESTICIDE" in lib or (unite == "µg/l" and limite in (0.1, 0.03, 0.5)):
        return "Pesticides"
    return "Autres"


def construire_dim_parametre(annees, noter):
    morceaux = []
    for annee in annees:
        for f in (STAGING / "resultats" / f"annee={annee}").glob("*.parquet"):
            df = pd.read_parquet(f, columns=["cdparametresiseeaux", "cdparametre", "libminparametre",
                                             "cdunitereferencesiseeaux", "limite_max"])
            morceaux.append(df.drop_duplicates("cdparametresiseeaux"))
    param = (pd.concat(morceaux).sort_values("limite_max", na_position="first")
             .drop_duplicates("cdparametresiseeaux", keep="last")
             .rename(columns={"cdparametresiseeaux": "cd_parametre", "cdparametre": "cd_sandre",
                              "libminparametre": "libelle", "cdunitereferencesiseeaux": "unite"}))
    param["famille"] = [famille_parametre(l, u, m) for l, u, m in zip(param["libelle"], param["unite"], param["limite_max"])]
    param = param.drop(columns=["limite_max"])
    config.DOSSIER_AUDIT.mkdir(parents=True, exist_ok=True)
    param.sort_values(["famille", "libelle"]).to_csv(config.DOSSIER_AUDIT / "parametres_familles.csv",
                                                      index=False, sep=";", encoding="utf-8-sig")
    noter(f"  dim_parametre : {len(param):,} paramètres ; familles : "
          + ", ".join(f"{k} {v}" for k, v in param["famille"].value_counts().items()))
    return param


def construire_dim_date(plv):
    jours = pd.date_range(plv["dateprel"].min(), plv["dateprel"].max(), freq="D")
    mois = jours.month
    return pd.DataFrame({
        "date_key": jours.strftime("%Y%m%d").astype(int),
        "date": jours.date,
        "annee": jours.year,
        "mois": mois,
        "annee_mois": jours.strftime("%Y-%m"),
        "trimestre": jours.quarter,
        "saison": pd.Series(mois).map(lambda m: "Été" if m in config.MOIS_ETE
                                      else "Hiver" if m in config.MOIS_HIVER else "Intersaison").values,
    })


# ------------------------------------------------------------------ faits ---
def construire_fait_prelevement(plv, noter):
    cle = ["referenceprel", "cdreseau"]
    en_double = plv[plv.duplicated(cle, keep=False)]
    nb_quarantaine = mettre_en_quarantaine(en_double, "prelevements_reseau_en_double",
                                           "même prélèvement et même réseau sur plusieurs lignes différentes")
    plv = plv.drop_duplicates(cle, keep="first")

    bact, chim = plv["plvconformitebacterio"], plv["plvconformitechimique"]
    rbact, rchim = plv["plvconformitereferencebact"], plv["plvconformitereferencechim"]
    fait = pd.DataFrame({
        "reference_prel": plv["referenceprel"],
        "cd_reseau": plv["cdreseau"],
        "date_key": plv["dateprel"].dt.strftime("%Y%m%d").astype(int),
        "cd_dept": plv["cddept"],
        "preleve_en_amont": plv["cdreseauamont"].notna(),
        "mesure_bacterio": bact.isin(["C", "N"]),
        "mesure_chimique": chim.isin(["C", "N", "D"]),
        "mesure_ref_bacterio": rbact.isin(["C", "N"]),
        "mesure_ref_chimique": rchim.isin(["C", "N"]),
        "nc_bacterio_limite": bact.eq("N"),
        "nc_chimique_limite": chim.isin(config.CODES_NON_CONFORMES_CHIMIQUE),
        "nc_chimique_derogation": chim.eq("D"),
        "nc_bacterio_reference": rbact.eq("N"),
        "nc_chimique_reference": rchim.eq("N"),
    })
    fait["mesure_sanitaire"] = fait["mesure_bacterio"] | fait["mesure_chimique"]
    fait["nc_sanitaire"] = fait["nc_bacterio_limite"] | fait["nc_chimique_limite"]
    fait["mesure_fonctionnement"] = fait["mesure_ref_bacterio"] | fait["mesure_ref_chimique"]
    fait["nc_fonctionnement"] = fait["nc_bacterio_reference"] | fait["nc_chimique_reference"]
    noter(f"  fait_prelevement : {len(fait):,} lignes ; {nb_quarantaine} lignes en quarantaine (doublons prélèvement x réseau)")
    return fait


def construire_faits_analyses(annees, fait_prel, reseaux, noter):
    """Parcourt les résultats département par département (mémoire limitée) et produit :
    fait_depassement (détail des seuls dépassements) et agg_analyses_limite (comptages)."""
    prel_reseau = fait_prel[["reference_prel", "cd_reseau", "date_key"]]
    prel_region = (prel_reseau.merge(reseaux[["cd_reseau", "region_code"]], on="cd_reseau", how="left")
                   .drop_duplicates(["reference_prel", "region_code"])[["reference_prel", "region_code", "date_key"]])
    prelevements_connus = set(prel_reseau["reference_prel"])

    depassements, comptages = [], []
    orphelines = total_limite = 0
    for annee in annees:
        for f in sorted((STAGING / "resultats" / f"annee={annee}").glob("*.parquet")):
            res = pd.read_parquet(f, columns=COLONNES_RESULTAT)
            orphelines += int((~res["referenceprel"].isin(prelevements_connus)).sum())
            res = res[res["limitequal"].notna()].copy()
            total_limite += len(res)
            res["depasse"] = ((res["limite_max"].notna() & (res["valtraduite"] > res["limite_max"]))
                              | (res["limite_min"].notna() & (res["valtraduite"] < res["limite_min"])))

            # Comptages : une analyse compte une fois par région (même si plusieurs réseaux de la région)
            par_region = res.merge(prel_region, left_on="referenceprel", right_on="reference_prel")
            par_region["annee_mois"] = (par_region["date_key"] // 100).astype(str).str.replace(r"(\d{4})(\d{2})", r"\1-\2", regex=True)
            comptages.append(par_region.groupby(["cdparametresiseeaux", "region_code", "annee_mois"])
                             .agg(nb_analyses=("depasse", "size"), nb_depassements=("depasse", "sum")).reset_index())

            # Détail : seulement les dépassements, rattachés à chaque réseau concerné
            dep = res[res["depasse"]].merge(prel_reseau, left_on="referenceprel", right_on="reference_prel")
            depassements.append(dep)

    agg = (pd.concat(comptages).groupby(["cdparametresiseeaux", "region_code", "annee_mois"]).sum().reset_index()
           .rename(columns={"cdparametresiseeaux": "cd_parametre"}))
    agg["annee"] = agg["annee_mois"].str[:4].astype(int)
    agg["dans_portefeuille"] = agg["region_code"].isin(config.REGIONS_PORTEFEUILLE)

    dep = pd.concat(depassements, ignore_index=True)
    fait_dep = pd.DataFrame({
        "reference_prel": dep["reference_prel"], "cd_reseau": dep["cd_reseau"], "date_key": dep["date_key"],
        "cd_parametre": dep["cdparametresiseeaux"], "valeur": dep["valtraduite"],
        "limite_min": dep["limite_min"], "limite_max": dep["limite_max"], "unite": dep["limite_unite"],
        "reference_analyse": dep["referenceanl"],
    })
    noter(f"  analyses avec limite lues : {total_limite:,} ; analyses sans prélèvement correspondant (orphelines) : {orphelines:,}")
    noter(f"  fait_depassement : {len(fait_dep):,} lignes ({fait_dep[['reference_prel', 'cd_parametre']].drop_duplicates().shape[0]:,} "
          f"dépassements distincts avant rattachement aux réseaux)")
    noter(f"  agg_analyses_limite : {len(agg):,} lignes")
    return fait_dep, agg, orphelines


# ----------------------------------------------------------------- main -----
def main():
    parser = argparse.ArgumentParser(description="Construit le modèle en étoile (marts) à partir du staging.")
    parser.add_argument("--annees", type=int, nargs="+", default=config.ANNEES)
    args = parser.parse_args()

    lignes = []

    def noter(texte=""):
        print(texte)
        lignes.append(texte)

    debut = time.time()
    noter("===== Lecture du staging =====")
    colonnes = ["referenceprel", "cdreseau", "cddept", "cdreseauamont", "dateprel", "annee",
                "plvconformitebacterio", "plvconformitechimique", "plvconformitereferencebact", "plvconformitereferencechim"]
    plv = pd.concat([pd.read_parquet(STAGING / "prelevements" / f"annee={a}.parquet", columns=colonnes)
                     for a in args.annees], ignore_index=True)
    noter(f"  {len(plv):,} lignes prélèvement x réseau ; {plv['referenceprel'].nunique():,} prélèvements distincts")

    noter("\n===== Dimensions =====")
    communes = construire_dim_commune(noter)
    pont, nb_inconnues = construire_pont(args.annees, communes, noter)
    reseaux = construire_dim_reseau(pont, communes, plv, noter)
    parametres = construire_dim_parametre(args.annees, noter)
    dates = construire_dim_date(plv)

    noter("\n===== Faits =====")
    fait_prel = construire_fait_prelevement(plv, noter)
    fait_dep, agg, orphelines = construire_faits_analyses(args.annees, fait_prel, reseaux, noter)

    noter("\n===== Contrôles (plan de recette) =====")
    communes_eau = pont["code_insee"].unique()
    pop = communes.set_index("code_insee")["population"]
    pop_trouvee = pop.reindex(communes_eau).dropna()
    noter(f"  R05 communes du fichier eau absentes de l'INSEE : {nb_inconnues:,} sur {len(communes_eau):,} "
          f"(liste dans quarantaine/communes_absentes_insee.csv)")
    for annee in args.annees:
        p = pont[pont["annee"] == annee].merge(communes[["code_insee", "population"]], on="code_insee")
        reparti = (p["population"] * p["poids_population"]).sum()
        attendu = p.drop_duplicates("code_insee")["population"].sum()
        noter(f"  R06 {annee} : population répartie entre réseaux {reparti:,.0f} = population des communes desservies "
              f"{attendu:,.0f} -> {'OK' if abs(reparti - attendu) < 1 else 'ÉCART'}")
    noter(f"  R03 analyses orphelines : {orphelines:,} (attendu : 0)")
    noter(f"  R07 réseaux avec moins de {config.MIN_PRELEVEMENTS_SCORE} prélèvements sur la période : "
          f"{int((~reseaux['donnees_suffisantes']).sum()):,} sur {len(reseaux):,}")
    noter(f"  Prélèvements en dérogation (D) comptés non conformes : "
          f"{fait_prel.drop_duplicates('reference_prel')['nc_chimique_derogation'].sum():,}")
    familles = fait_dep.drop_duplicates(["reference_prel", "cd_parametre"]).merge(
        parametres[["cd_parametre", "famille"]], on="cd_parametre", how="left")["famille"].value_counts(normalize=True)
    noter("  Répartition des dépassements par famille (aperçu H2) : "
          + ", ".join(f"{k} {v:.1%}" for k, v in familles.items()))

    noter("\n===== Écriture des marts =====")
    for nom, df in [("fait_prelevement", fait_prel), ("fait_depassement", fait_dep), ("agg_analyses_limite", agg),
                    ("dim_date", dates), ("dim_reseau", reseaux), ("dim_commune", communes),
                    ("dim_parametre", parametres), ("pont_reseau_commune", pont)]:
        noter(f"  {nom:<22} {ecrire(df, nom):>12,} lignes")
    taille = sum(f.stat().st_size for f in MARTS.glob("*.parquet"))
    noter(f"\nTaille totale des marts : {taille / 1e6:,.1f} Mo  (durée : {time.time() - debut:,.0f} s)")

    rapport = config.DOSSIER_AUDIT / f"marts_{'_'.join(map(str, args.annees))}.txt"
    rapport.write_text("\n".join(lignes), encoding="utf-8")
    print(f"Rapport écrit dans {rapport}")


if __name__ == "__main__":
    main()
