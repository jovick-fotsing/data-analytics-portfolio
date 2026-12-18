"""
Phase 1 - Test des jointures entre les fichiers de l'eau et le référentiel INSEE.

Questions vérifiées :
  1. Le fichier réseau <-> commune (DIS_COM_UDI) : quel est son grain ? (que représente une ligne)
  2. Les réseaux des prélèvements (PLV) du département testé existent-ils tous dans DIS_COM_UDI ?
  3. Les communes de DIS_COM_UDI se retrouvent-elles dans le fichier INSEE des populations ?
  4. Quelle population est couverte par le département testé ?

Utilisation (depuis le dossier src/) :
    python 02_test_jointures.py --data-dir "C:/Users/fotsi/Dev/data-eau/raw/2025" --annee 2025 --dept 031 ^
        --insee "C:/Users/fotsi/Dev/data-eau/ref/insee/donnees_communes.csv"

Le rapport est affiché et enregistré dans data-eau/audit/ (hors dépôt Git).
"""

import argparse
import csv
import re
from pathlib import Path

import pandas as pd

MOTIF_CODE_COMMUNE = re.compile(r"^(\d{5}|2[AB]\d{3})$")  # ex. 31555, 2A004


def lire_eau(chemin: Path) -> pd.DataFrame:
    """Fichiers du ministère : virgule, UTF-8, tout en texte (on garde les zéros des codes)."""
    return pd.read_csv(chemin, sep=",", dtype=str, encoding="utf-8", low_memory=False)


def lire_insee(chemin: Path) -> pd.DataFrame:
    """Fichier INSEE : on détecte le séparateur (souvent ';') et l'encodage, tout en texte."""
    for enc in ("utf-8-sig", "latin-1"):
        try:
            with open(chemin, encoding=enc) as fh:
                entete = fh.readline()
            sep = csv.Sniffer().sniff(entete, delimiters=";,\t").delimiter
            return pd.read_csv(chemin, sep=sep, dtype=str, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Impossible de lire {chemin}")


def code_commune_insee(df: pd.DataFrame):
    """Trouve (ou reconstruit) le code commune à 5 caractères dans le fichier INSEE.

    Cas 1 : une colonne contient déjà des codes à 5 caractères (ex. 31555).
    Cas 2 : le code est découpé en département (31) + numéro de commune (555) : on les recolle.
    """
    for col in df.columns:
        valeurs = df[col].dropna().astype(str).str.strip()
        if len(valeurs) and valeurs.str.match(MOTIF_CODE_COMMUNE).mean() > 0.95:
            return df[col].str.strip(), f"colonne '{col}' (code complet)"
    col_dep = next((c for c in df.columns if c.upper() in ("DEP", "CODDEP", "CODE DÉPARTEMENT", "CODE DEPARTEMENT")), None)
    col_com = next((c for c in df.columns if c.upper() in ("COM", "CODCOM", "CODE COMMUNE")), None)
    if col_dep and col_com:
        dep = df[col_dep].str.strip()
        com = df[col_com].str.strip()
        code = dep.where(dep.str.len() == 3, dep.str.zfill(2)) + com.where(dep.str.len() == 2, com.str[-2:])
        return code, f"colonnes '{col_dep}' + '{col_com}' recollées"
    return None, "INTROUVABLE"


def colonne_population(df: pd.DataFrame):
    """Cherche la population municipale (PMUN), sinon une colonne 'population municipale'."""
    for col in df.columns:
        if col.upper() == "PMUN" or "municipale" in col.lower():
            return col
    return None


def main() -> None:
    p = argparse.ArgumentParser(description="Test des jointures eau <-> communes <-> INSEE")
    p.add_argument("--data-dir", required=True)
    p.add_argument("--annee", required=True)
    p.add_argument("--dept", required=True)
    p.add_argument("--insee", required=True, help="Chemin du fichier INSEE des communes (donnees_communes.csv)")
    a = p.parse_args()

    data_dir = Path(a.data_dir)
    audit_dir = data_dir.parent.parent / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)
    lignes = []

    def out(t: str = "") -> None:
        print(t)
        lignes.append(t)

    udi = lire_eau(next(data_dir.rglob(f"DIS_COM_UDI_{a.annee}*")))
    plv = lire_eau(next(data_dir.rglob(f"DIS_PLV_{a.annee}_{a.dept}*")))
    insee = lire_insee(Path(a.insee))

    out(f"Test des jointures - année {a.annee} - département {a.dept}")

    # 1) Grain du fichier réseau <-> commune
    out("\n=== 1. FICHIER RÉSEAU <-> COMMUNE (DIS_COM_UDI) ===")
    out(f"  Colonnes : {list(udi.columns)}")
    out(f"  {len(udi)} lignes | {udi['inseecommune'].nunique()} communes | {udi['cdreseau'].nunique()} réseaux")
    cle = ["inseecommune", "quartier", "cdreseau"]
    out(f"  Doublons sur {cle} : {udi.duplicated(subset=cle).sum()}")
    reseaux_par_commune = udi.groupby("inseecommune")["cdreseau"].nunique()
    out(f"  Communes desservies par plusieurs réseaux : {(reseaux_par_commune > 1).sum()} "
        f"({round(100 * (reseaux_par_commune > 1).mean(), 1)} %)")
    communes_par_reseau = udi.groupby("cdreseau")["inseecommune"].nunique()
    out(f"  Réseaux qui desservent plusieurs communes : {(communes_par_reseau > 1).sum()} "
        f"({round(100 * (communes_par_reseau > 1).mean(), 1)} %)")

    # 2) PLV -> DIS_COM_UDI
    out("\n=== 2. PRÉLÈVEMENTS -> RÉSEAUX (clé cdreseau) ===")
    reseaux_plv = set(plv["cdreseau"].dropna())
    manquants = reseaux_plv - set(udi["cdreseau"].dropna())
    out(f"  Réseaux du département {a.dept} dans PLV : {len(reseaux_plv)} | absents de DIS_COM_UDI : {len(manquants)}")
    if manquants:
        out(f"  Exemples absents : {sorted(manquants)[:10]}")

    # 3) DIS_COM_UDI -> INSEE
    out("\n=== 3. COMMUNES -> INSEE (clé code commune) ===")
    out(f"  Colonnes INSEE : {list(insee.columns)}")
    code, comment = code_commune_insee(insee)
    out(f"  Code commune INSEE trouvé via : {comment}")
    col_pop = colonne_population(insee)
    out(f"  Colonne population : {col_pop}")
    if code is None or col_pop is None:
        out("  ARRÊT : envoyer la ligne 'Colonnes INSEE' ci-dessus pour adapter le script.")
    else:
        ref = pd.DataFrame({"code": code, "pop": pd.to_numeric(insee[col_pop].str.replace(r"\s", "", regex=True), errors="coerce")})
        communes_eau = set(udi["inseecommune"].dropna())
        introuvables = sorted(communes_eau - set(ref["code"]))
        out(f"  Communes de l'eau : {len(communes_eau)} | introuvables dans INSEE : {len(introuvables)} "
            f"({round(100 * len(introuvables) / len(communes_eau), 2)} %)")
        if introuvables:
            noms = udi.drop_duplicates("inseecommune").set_index("inseecommune")["nomcommune"]
            out("  Exemples introuvables : " + ", ".join(f"{c} {noms.get(c, '')}" for c in introuvables[:10]))
        out(f"  Population France (INSEE) : {int(ref['pop'].sum()):,}".replace(",", " "))
        pop_eau = ref[ref["code"].isin(communes_eau)]["pop"].sum()
        out(f"  Population des communes présentes dans l'eau : {int(pop_eau):,} ({round(100 * pop_eau / ref['pop'].sum(), 1)} %)".replace(",", " "))

        # 4) Population du département testé
        communes_dept = set(plv["inseecommuneprinc"].dropna())
        pop_dept = ref[ref["code"].isin(communes_dept)]["pop"].sum()
        out(f"\n=== 4. DÉPARTEMENT {a.dept} ===")
        out(f"  Communes avec au moins un prélèvement en {a.annee} : {len(communes_dept)} | population : {int(pop_dept):,}".replace(",", " "))

    rapport = audit_dir / f"jointures_{a.annee}_{a.dept}.txt"
    rapport.write_text("\n".join(lignes), encoding="utf-8")
    print(f"\nRapport enregistré dans : {rapport}")


if __name__ == "__main__":
    main()
