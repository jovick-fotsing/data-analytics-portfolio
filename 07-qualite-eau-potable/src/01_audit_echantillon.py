"""
Phase 1 - Audit d'un échantillon des données du contrôle sanitaire de l'eau.

But : charger les fichiers d'UN département pour UNE année et vérifier,
avant tout engagement, que les données sont exploitables :
  - nombre de lignes et de colonnes de chaque fichier ;
  - valeurs manquantes par colonne ;
  - doublons sur les clés ;
  - liens entre les fichiers (prélèvements <-> résultats <-> communes) ;
  - premières répartitions utiles (conformité, paramètres les plus mesurés).

Utilisation (depuis le dossier src/) :
    python 01_audit_echantillon.py --data-dir "C:/Users/fotsi/Dev/data-eau/raw/2025" --annee 2025 --dept 031

Le rapport est affiché à l'écran ET enregistré dans un fichier texte
(dossier data-eau/audit/, hors dépôt Git).
"""

import argparse
import sys
from pathlib import Path

import pandas as pd


def lire_csv(chemin: Path) -> pd.DataFrame:
    """Lit un fichier du ministère.

    - dtype=str : on garde TOUT en texte au départ. Sinon pandas transforme
      "001" en 1 et on perd les zéros des codes (département, réseau, commune).
    - encoding="utf-8" : les fichiers sont en UTF-8 (les accents s'affichaient
      mal dans PowerShell car il les lisait avec un autre encodage).
    """
    return pd.read_csv(chemin, sep=",", dtype=str, encoding="utf-8", low_memory=False)


def trouver_fichiers(data_dir: Path, annee: str, dept: str) -> dict:
    """Repère les fichiers du département demandé, classés par type (PLV, RESULT, autres)."""
    tous = sorted(p for p in data_dir.rglob("*") if p.is_file())
    du_dept = [p for p in tous if p.stem.endswith(f"_{annee}_{dept}")]
    fichiers = {"PLV": None, "RESULT": None, "AUTRES": []}
    for p in du_dept:
        nom = p.name.upper()
        if "_PLV_" in nom:
            fichiers["PLV"] = p
        elif "_RESULT_" in nom:
            fichiers["RESULT"] = p
        else:
            fichiers["AUTRES"].append(p)
    # Types de fichiers présents (ex. DIS_PLV, DIS_RESULT...) pour repérer un éventuel 3e type
    fichiers["TYPES_PRESENTS"] = sorted({"_".join(p.stem.split("_")[:-2]) for p in tous})
    return fichiers


def profil(df: pd.DataFrame, nom: str, out) -> None:
    """Affiche la taille, les colonnes et le taux de valeurs manquantes."""
    out(f"\n=== {nom} : {len(df):,} lignes x {df.shape[1]} colonnes ===".replace(",", " "))
    manquants = (df.isna() | (df == "")).mean().mul(100).round(1)
    for col in df.columns:
        exemple = df[col].dropna()
        exemple = exemple[exemple != ""].head(1).tolist()
        out(f"  {col:<32} manquants : {manquants[col]:>5} %   exemple : {exemple[0][:40] if exemple else '-'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit d'un échantillon (1 département, 1 année)")
    parser.add_argument("--data-dir", required=True, help="Dossier contenant les fichiers décompressés de l'année")
    parser.add_argument("--annee", required=True, help="Année des fichiers, ex. 2025")
    parser.add_argument("--dept", required=True, help="Code département sur 3 caractères, ex. 031")
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    audit_dir = data_dir.parent.parent / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)
    rapport = audit_dir / f"audit_{args.annee}_{args.dept}.txt"
    lignes = []

    def out(texte: str = "") -> None:
        print(texte)
        lignes.append(texte)

    f = trouver_fichiers(data_dir, args.annee, args.dept)
    out(f"Audit des données - année {args.annee} - département {args.dept}")
    out(f"Types de fichiers présents dans le dossier : {f['TYPES_PRESENTS']}")
    out(f"Fichier PLV    : {f['PLV'].name if f['PLV'] else 'INTROUVABLE'}")
    out(f"Fichier RESULT : {f['RESULT'].name if f['RESULT'] else 'INTROUVABLE'}")
    out(f"Autres fichiers du département : {[p.name for p in f['AUTRES']]}")
    if not f["PLV"] or not f["RESULT"]:
        out("ARRÊT : fichier PLV ou RESULT introuvable pour ce département.")
        rapport.write_text("\n".join(lignes), encoding="utf-8")
        sys.exit(1)

    plv = lire_csv(f["PLV"])
    res = lire_csv(f["RESULT"])

    # 1) Profil de chaque fichier
    profil(plv, f"PRÉLÈVEMENTS ({f['PLV'].name})", out)
    profil(res, f"RÉSULTATS ({f['RESULT'].name})", out)

    # 2) Doublons
    out("\n=== DOUBLONS ===")
    out(f"  Lignes entièrement identiques dans PLV    : {plv.duplicated().sum()}")
    out(f"  Lignes entièrement identiques dans RESULT : {res.duplicated().sum()}")
    n_prel = plv["referenceprel"].nunique()
    out(f"  PLV : {len(plv)} lignes pour {n_prel} prélèvements distincts "
        f"(écart = {len(plv) - n_prel} : un même prélèvement peut concerner plusieurs communes ou réseaux)")
    cle_plv = ["referenceprel", "cdreseau", "inseecommuneprinc"]
    cle_plv = [c for c in cle_plv if c in plv.columns]
    out(f"  PLV : doublons sur la clé {cle_plv} : {plv.duplicated(subset=cle_plv).sum()}")

    # 3) Liens entre fichiers
    out("\n=== LIENS ENTRE FICHIERS (clé referenceprel) ===")
    refs_plv = set(plv["referenceprel"].dropna())
    if "referenceprel" in res.columns:
        refs_res = set(res["referenceprel"].dropna())
        out(f"  Prélèvements PLV sans aucun résultat     : {len(refs_plv - refs_res)} sur {len(refs_plv)}")
        out(f"  Résultats sans prélèvement dans PLV      : {len(refs_res - refs_plv)} sur {len(refs_res)}")
        out(f"  Nombre moyen d'analyses par prélèvement  : {round(len(res) / max(len(refs_res), 1), 1)}")
    else:
        out("  Colonne referenceprel absente de RESULT : lien à revoir.")

    # 4) Premières répartitions (pour vérifier que les données répondent à la question métier)
    out("\n=== CONFORMITÉ DES PRÉLÈVEMENTS (C = conforme, N = non conforme, autres codes à documenter) ===")
    for col in [c for c in plv.columns if c.startswith("plvconformite")]:
        repartition = plv.drop_duplicates("referenceprel")[col].fillna("(vide)").value_counts()
        out(f"  {col:<32} " + "  ".join(f"{k}={v}" for k, v in repartition.items()))

    col_param = next((c for c in ["libmajparametre", "libminparametre", "cdparametre"] if c in res.columns), None)
    if col_param:
        out(f"\n=== 15 PARAMÈTRES LES PLUS MESURÉS (colonne {col_param}) ===")
        for k, v in res[col_param].value_counts().head(15).items():
            out(f"  {v:>7}  {k}")

    out(f"\nDates de prélèvement : du {plv['dateprel'].min()} au {plv['dateprel'].max()}")
    out(f"Communes couvertes : {plv['inseecommuneprinc'].nunique()}  |  Réseaux (UDI) : {plv['cdreseau'].nunique()}")

    rapport.write_text("\n".join(lignes), encoding="utf-8")
    print(f"\nRapport enregistré dans : {rapport}")


if __name__ == "__main__":
    main()
