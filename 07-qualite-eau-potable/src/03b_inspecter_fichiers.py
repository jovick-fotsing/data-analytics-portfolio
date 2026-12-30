"""
03b_inspecter_fichiers.py — Inspection des fichiers bruts AVANT d'écrire le nettoyage.

« On goûte avant d'assaisonner » : ce script ne modifie rien, il regarde et il note.
Il répond aux questions laissées ouvertes en phase 3 (docs/technique/architecture.md, § 7) :
  1. Les fichiers ont-ils les mêmes colonnes d'un département à l'autre et d'une année à l'autre ?
  2. Quels codes de conformité existent vraiment (C, N, S… autre chose ?) et combien de fois ?
  3. Un prélèvement est-il toujours rattaché à un seul réseau (cdreseau) ?
  4. À quoi ressemblent valtraduite, limitequal et refqual (nombre, texte, unité) ?

Usage (depuis le dossier 07-qualite-eau-potable) :
    python src/03b_inspecter_fichiers.py
    python src/03b_inspecter_fichiers.py --annees 2025 --dept 031

Le rapport est écrit dans data-eau/audit/inspection_<années>.txt
"""

import argparse
import re
from collections import Counter, defaultdict

import pandas as pd

import config

MOTIF = re.compile(r"^DIS_(PLV|RESULT|COM_UDI)_(\d{4})(?:_(\w+))?\.txt$", re.IGNORECASE)


def lister_fichiers(annee):
    """Range les fichiers d'une année par type : {'PLV': {dept: chemin}, 'RESULT': {...}, 'COM_UDI': {...}}."""
    rangement = defaultdict(dict)
    autres = []
    for chemin in sorted((config.DOSSIER_RAW / str(annee)).rglob("*")):
        if not chemin.is_file() or chemin.name.startswith("_"):
            continue
        trouve = MOTIF.match(chemin.name)
        if trouve:
            rangement[trouve.group(1).upper()][trouve.group(3) or "national"] = chemin
        else:
            autres.append(chemin.name)
    return rangement, autres


def entete(chemin):
    return tuple(pd.read_csv(chemin, sep=",", dtype=str, encoding="utf-8", nrows=0).columns)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--annees", type=int, nargs="+", default=config.ANNEES)
    parser.add_argument("--dept", default="031", help="département pour les exemples de valeurs")
    args = parser.parse_args()

    lignes = []

    def noter(texte=""):
        print(texte)
        lignes.append(texte)

    entetes_par_type = defaultdict(Counter)
    codes_conformite = defaultdict(Counter)
    multi_reseaux = 0
    total_prelevements = 0

    for annee in args.annees:
        rangement, autres = lister_fichiers(annee)
        noter(f"===== {annee} =====")
        for type_fichier in ("PLV", "RESULT", "COM_UDI"):
            noter(f"  {type_fichier} : {len(rangement[type_fichier])} fichier(s)")
        if autres:
            noter(f"  Autres fichiers non reconnus : {autres}")

        # 1. Les colonnes sont-elles identiques partout ?
        for type_fichier, fichiers in rangement.items():
            for chemin in fichiers.values():
                entetes_par_type[type_fichier][entete(chemin)] += 1

        # 2 et 3. Codes de conformité et lien prélèvement -> réseau (fichiers PLV, peu volumineux)
        for dept, chemin in rangement["PLV"].items():
            colonnes = entete(chemin)
            col_conf = [c for c in colonnes if c.lower().startswith("plvconformite")]
            utiles = ["referenceprel", "cdreseau"] + col_conf
            plv = pd.read_csv(chemin, sep=",", dtype=str, encoding="utf-8",
                              usecols=[c for c in utiles if c in colonnes])
            for col in col_conf:
                codes_conformite[col].update(plv[col].fillna("(vide)"))
            if {"referenceprel", "cdreseau"} <= set(plv.columns):
                nb_reseaux = plv.dropna(subset=["cdreseau"]).groupby("referenceprel")["cdreseau"].nunique()
                multi_reseaux += int((nb_reseaux > 1).sum())
                total_prelevements += plv["referenceprel"].nunique()

    noter("\n===== 1. Colonnes par type de fichier =====")
    for type_fichier, versions in entetes_par_type.items():
        if len(versions) == 1:
            colonnes, nb = next(iter(versions.items()))
            noter(f"{type_fichier} : mêmes colonnes dans les {nb} fichiers")
            noter(f"   {list(colonnes)}")
        else:
            noter(f"{type_fichier} : ATTENTION, {len(versions)} versions de colonnes différentes")
            for colonnes, nb in versions.most_common():
                noter(f"   ({nb} fichiers) {list(colonnes)}")

    noter("\n===== 2. Codes de conformité (toutes années) =====")
    for col, compteur in codes_conformite.items():
        total = sum(compteur.values())
        detail = ", ".join(f"{code} = {nb:,} ({nb / total:.2%})" for code, nb in compteur.most_common())
        noter(f"{col} : {detail}")
    noter("(compté en lignes du fichier PLV : un prélèvement peut apparaître sur plusieurs lignes)")

    noter("\n===== 3. Prélèvements rattachés à plusieurs réseaux =====")
    noter(f"{multi_reseaux:,} prélèvement(s) sur {total_prelevements:,} ont plus d'un cdreseau")

    noter(f"\n===== 4. Exemples de valeurs (RESULT, {args.dept}, {args.annees[-1]}) =====")
    rangement, _ = lister_fichiers(args.annees[-1])
    chemin_result = rangement["RESULT"].get(args.dept)
    if chemin_result is None:
        noter(f"Fichier RESULT du département {args.dept} introuvable")
    else:
        result = pd.read_csv(chemin_result, sep=",", dtype=str, encoding="utf-8")
        for col in ("valtraduite", "limitequal", "refqual"):
            if col in result.columns:
                rempli = result[col].dropna()
                noter(f"\n{col} : {len(rempli):,} valeurs renseignées sur {len(result):,}")
                noter("   10 valeurs les plus fréquentes : "
                      + " | ".join(f"{v} ({n})" for v, n in rempli.value_counts().head(10).items()))
                non_numeriques = rempli[pd.to_numeric(rempli.str.replace(",", "."), errors="coerce").isna()]
                noter(f"   valeurs non numériques : {len(non_numeriques):,}"
                      + (" ; exemples : " + " | ".join(non_numeriques.unique()[:8]) if len(non_numeriques) else ""))
        noter("\n15 lignes d'exemple :")
        noter(result.sample(min(15, len(result)), random_state=7).to_string(max_colwidth=40))

    sortie = config.DOSSIER_AUDIT / f"inspection_{'_'.join(map(str, args.annees))}.txt"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text("\n".join(lignes), encoding="utf-8")
    print(f"\nRapport écrit dans {sortie}")


if __name__ == "__main__":
    main()
