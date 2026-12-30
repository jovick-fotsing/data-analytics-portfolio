"""
04_staging.py — Transformation : fichiers bruts (raw, CSV) -> tables nettoyées (staging, Parquet).

Ce que fait le script, pour chaque année :
  - PRÉLÈVEMENTS (fichiers PLV, un par département) : lecture en texte, nettoyage des espaces,
    dates converties, codes de conformité contrôlés (C, N, D, S ou vide), lignes identiques supprimées.
    Une ligne = un prélèvement x un réseau (un prélèvement fait en amont est rattaché à chaque réseau
    qu'il alimente : voir la documentation officielle, page 9).
  - RÉSULTATS (fichiers RESULT, un par département) : résultat numérique converti, et découpage du texte
    des limites et références de qualité (« <=0,1 µg/L » -> max = 0.1, unité = µg/L).
  - LIEN RÉSEAU <-> COMMUNE (fichier COM_UDI) : nettoyage simple.

Rien n'est encore « métier » ici (pas de taux, pas de drapeau de non-conformité) : ça viendra
dans 05_marts.py. Le staging rend les données propres et fiables, c'est tout.

Sorties (dans data-eau/staging/) :
    prelevements/annee=<AAAA>.parquet
    resultats/annee=<AAAA>/dept=<DDD>.parquet     (découpé par département : fichiers volumineux)
    com_udi/annee=<AAAA>.parquet
Rapport : data-eau/audit/staging_<années>.txt

Usage (depuis le dossier 07-qualite-eau-potable) :
    python src/04_staging.py
    python src/04_staging.py --annees 2025
"""

import argparse
import re
import sys
import time
from collections import Counter
from functools import lru_cache

import pandas as pd

import config

try:
    import pyarrow  # noqa: F401  (moteur d'écriture Parquet)
except ImportError:
    sys.exit("[ERREUR] Le module pyarrow manque. Installez-le avec :  python -m pip install pyarrow")

MOTIF_FICHIER = re.compile(r"^DIS_(PLV|RESULT|COM_UDI)_(\d{4})(?:_(\w+))?\.txt$", re.IGNORECASE)
CODES_AUTORISES = {"C", "N", "D", "S"}
COLONNES_CONFORMITE = [
    "plvconformitebacterio", "plvconformitechimique",
    "plvconformitereferencebact", "plvconformitereferencechim",
]
COLONNES_RESULT_INUTILES = ["libwebparametre"]  # 100 % vide (audit phase 1)
MOTIF_SEUIL = re.compile(r"(<=|>=|<|>)\s*([-+]?\d+(?:[.,]\d+)?)")


def lire_csv(chemin, **options):
    return pd.read_csv(chemin, sep=",", dtype=str, encoding="utf-8", keep_default_na=False,
                       na_values=[""], **options)


def nettoyer_texte(df):
    """Supprime les espaces autour des textes et remplace les textes vides par une vraie valeur manquante."""
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].str.strip().replace("", pd.NA)
    return df


def vers_nombre(serie):
    return pd.to_numeric(serie.str.replace(",", ".", regex=False), errors="coerce")


@lru_cache(maxsize=None)
def decouper_exigence(texte):
    """« >=6,5 et <=9 unité pH » -> (6.5, 9.0, 'unité pH', True).
    Retourne (min, max, unité, lecture_reussie). Calculé une seule fois par texte différent."""
    if texte is None or texte != texte:  # valeur manquante
        return (None, None, None, True)
    seuils = MOTIF_SEUIL.findall(texte)
    if not seuils:
        return (None, None, None, False)
    minimum = maximum = None
    for operateur, nombre in seuils:
        valeur = float(nombre.replace(",", "."))
        if operateur.startswith(">"):
            minimum = valeur
        else:
            maximum = valeur
    fin_dernier_seuil = list(MOTIF_SEUIL.finditer(texte))[-1].end()
    unite = texte[fin_dernier_seuil:].strip() or None
    return (minimum, maximum, unite, True)


def ajouter_exigence(df, colonne, prefixe):
    decoupe = df[colonne].map(lambda t: decouper_exigence(t if isinstance(t, str) else None))
    df[f"{prefixe}_min"] = decoupe.map(lambda x: x[0]).astype("float64")
    df[f"{prefixe}_max"] = decoupe.map(lambda x: x[1]).astype("float64")
    df[f"{prefixe}_unite"] = decoupe.map(lambda x: x[2])
    return int((~decoupe.map(lambda x: x[3])).sum())


def normaliser_unite(serie):
    return serie.fillna("").str.lower().str.replace(" ", "", regex=False)


def lister_fichiers(annee):
    rangement = {"PLV": {}, "RESULT": {}, "COM_UDI": {}}
    for chemin in sorted((config.DOSSIER_RAW / str(annee)).rglob("*.txt")):
        trouve = MOTIF_FICHIER.match(chemin.name)
        if trouve:
            rangement[trouve.group(1).upper()][trouve.group(3) or "national"] = chemin
    if not rangement["PLV"]:
        sys.exit(f"[ERREUR] Aucun fichier PLV pour {annee}. Lancez d'abord 03_telecharger.py.")
    return rangement


def traiter_prelevements(fichiers, annee, noter):
    morceaux = [lire_csv(chemin) for chemin in fichiers.values()]
    plv = nettoyer_texte(pd.concat(morceaux, ignore_index=True))
    lignes_lues = len(plv)

    plv = plv.drop_duplicates()
    doublons_exacts = lignes_lues - len(plv)

    plv["dateprel"] = pd.to_datetime(plv["dateprel"], format="%Y-%m-%d", errors="coerce")
    dates_invalides = int(plv["dateprel"].isna().sum())
    hors_annee = int((plv["dateprel"].dt.year != annee).sum()) - dates_invalides

    codes_inconnus = Counter()
    for col in COLONNES_CONFORMITE:
        plv[col] = plv[col].str.upper()
        inconnus = plv.loc[plv[col].notna() & ~plv[col].isin(CODES_AUTORISES), col]
        codes_inconnus.update(f"{col}={code}" for code in inconnus)

    couples_doubles = int(plv.duplicated(subset=["referenceprel", "cdreseau"]).sum())
    plv["annee"] = annee

    sortie = config.DOSSIER_STAGING / "prelevements" / f"annee={annee}.parquet"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    plv.to_parquet(sortie, index=False)

    noter(f"  PRÉLÈVEMENTS : {lignes_lues:,} lignes lues, {doublons_exacts:,} lignes identiques supprimées, "
          f"{len(plv):,} lignes écrites")
    noter(f"     prélèvements distincts : {plv['referenceprel'].nunique():,} ; "
          f"réseaux distincts : {plv['cdreseau'].nunique():,}")
    noter(f"     couples (prélèvement, réseau) encore en double : {couples_doubles:,} (attendu : 0)")
    noter(f"     dates illisibles : {dates_invalides:,} ; dates hors de {annee} : {hors_annee:,}")
    noter(f"     codes de conformité inattendus : {dict(codes_inconnus) or 'aucun'}")
    return plv["referenceprel"].nunique()


def traiter_resultats(fichiers, annee, noter):
    dossier = config.DOSSIER_STAGING / "resultats" / f"annee={annee}"
    dossier.mkdir(parents=True, exist_ok=True)
    total_lu = total_ecrit = echecs_limite = echecs_ref = 0
    avec_limite = unite_differente = 0
    exemples_unites = Counter()

    for dept, chemin in fichiers.items():
        res = nettoyer_texte(lire_csv(chemin))
        total_lu += len(res)
        res = res.drop(columns=[c for c in COLONNES_RESULT_INUTILES if c in res.columns]).drop_duplicates()

        res["valtraduite"] = vers_nombre(res["valtraduite"])
        echecs_limite += ajouter_exigence(res, "limitequal", "limite")
        echecs_ref += ajouter_exigence(res, "refqual", "reference")

        a_limite = res["limitequal"].notna()
        differente = a_limite & (normaliser_unite(res["limite_unite"]) != normaliser_unite(res["cdunitereferencesiseeaux"]))
        avec_limite += int(a_limite.sum())
        unite_differente += int(differente.sum())
        exemples_unites.update(zip(res.loc[differente, "limite_unite"].fillna("?"),
                                   res.loc[differente, "cdunitereferencesiseeaux"].fillna("?")))

        res["annee"] = annee
        res.to_parquet(dossier / f"dept={dept}.parquet", index=False)
        total_ecrit += len(res)

    noter(f"  RÉSULTATS : {len(fichiers)} départements, {total_lu:,} lignes lues, {total_ecrit:,} lignes écrites")
    noter(f"     analyses avec une limite de qualité : {avec_limite:,} ({avec_limite / max(total_ecrit, 1):.1%})")
    noter(f"     textes de limite illisibles : {echecs_limite:,} ; textes de référence illisibles : {echecs_ref:,}")
    noter(f"     unité de la limite différente de l'unité du résultat : {unite_differente:,} "
          f"({unite_differente / max(avec_limite, 1):.2%} des analyses avec limite)")
    if exemples_unites:
        noter("        exemples (unité de la limite / unité du résultat) : "
              + " | ".join(f"{a} / {b} ({n})" for (a, b), n in exemples_unites.most_common(8)))


def traiter_com_udi(fichiers, annee, noter):
    for chemin in fichiers.values():
        udi = nettoyer_texte(lire_csv(chemin)).drop_duplicates()
        udi["annee"] = annee
        sortie = config.DOSSIER_STAGING / "com_udi" / f"annee={annee}.parquet"
        sortie.parent.mkdir(parents=True, exist_ok=True)
        udi.to_parquet(sortie, index=False)
        noter(f"  LIEN RÉSEAU-COMMUNE : {len(udi):,} lignes, {udi['cdreseau'].nunique():,} réseaux, "
              f"{udi['inseecommune'].nunique():,} communes")


def main():
    parser = argparse.ArgumentParser(description="Nettoie les fichiers bruts et les écrit en Parquet.")
    parser.add_argument("--annees", type=int, nargs="+", default=config.ANNEES)
    args = parser.parse_args()

    lignes = []

    def noter(texte=""):
        print(texte)
        lignes.append(texte)

    debut_total = time.time()
    for annee in args.annees:
        debut = time.time()
        noter(f"===== {annee} =====")
        fichiers = lister_fichiers(annee)
        traiter_prelevements(fichiers["PLV"], annee, noter)
        traiter_resultats(fichiers["RESULT"], annee, noter)
        traiter_com_udi(fichiers["COM_UDI"], annee, noter)
        noter(f"  durée : {time.time() - debut:,.0f} s\n")

    taille = sum(f.stat().st_size for f in config.DOSSIER_STAGING.rglob("*.parquet"))
    noter(f"Taille totale du staging : {taille / 1e9:,.2f} Go  (durée totale : {time.time() - debut_total:,.0f} s)")

    rapport = config.DOSSIER_AUDIT / f"staging_{'_'.join(map(str, args.annees))}.txt"
    rapport.parent.mkdir(parents=True, exist_ok=True)
    rapport.write_text("\n".join(lignes), encoding="utf-8")
    print(f"Rapport écrit dans {rapport}")


if __name__ == "__main__":
    main()
