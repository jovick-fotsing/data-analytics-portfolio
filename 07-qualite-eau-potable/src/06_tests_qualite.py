"""
06_tests_qualite.py — Tests automatiques de qualité des marts (plan de recette, tests R01 à R07 + cohérence).

Chaque test affiche OK ou ÉCHEC, avec le chiffre mesuré. Le script se termine avec un code d'erreur
si un test bloquant échoue : on peut donc le lancer après chaque reconstruction, comme un contrôle
technique automatique (c'est le principe des tests de dbt, écrit ici en Python).

Usage (depuis le dossier 07-qualite-eau-potable) :
    python src/06_tests_qualite.py
Rapport : data-eau/audit/tests_qualite.txt
"""

import sys

import pandas as pd

import config

MARTS = config.DOSSIER_MARTS


def lire(nom, colonnes=None):
    chemin = MARTS / f"{nom}.parquet"
    if not chemin.exists():
        sys.exit(f"[ERREUR] {chemin} introuvable : lancez d'abord 05_marts.py")
    return pd.read_parquet(chemin, columns=colonnes)


def main():
    lignes, echecs = [], []

    def test(code, intitule, reussi, detail, bloquant=True):
        statut = "OK    " if reussi else ("ÉCHEC " if bloquant else "ALERTE")
        texte = f"[{statut}] {code} {intitule} : {detail}"
        print(texte)
        lignes.append(texte)
        if not reussi and bloquant:
            echecs.append(code)

    def info(texte):
        print(texte)
        lignes.append(texte)

    prel = lire("fait_prelevement")
    dep = lire("fait_depassement")
    agg = lire("agg_analyses_limite")
    dates = lire("dim_date", ["date_key", "annee"])
    reseaux = lire("dim_reseau")
    communes = lire("dim_commune", ["code_insee"])
    parametres = lire("dim_parametre", ["cd_parametre", "famille"])
    pont = lire("pont_reseau_commune")

    info("===== Volumes et unicité =====")
    par_annee = (prel.merge(dates, on="date_key").groupby("annee")["reference_prel"].nunique())
    variation = par_annee.pct_change().abs().max()
    test("R01", "prélèvements distincts par année", (par_annee > 0).all() and (variation < 0.2 or pd.isna(variation)),
         ", ".join(f"{a} = {n:,}" for a, n in par_annee.items()) + f" (variation maximale {variation:.1%})")
    doublons = int(prel.duplicated(["reference_prel", "cd_reseau"]).sum())
    test("R02", "un seul couple (prélèvement, réseau) par ligne", doublons == 0, f"{doublons:,} doublon(s)")

    info("\n===== Intégrité des liens (chaque clé du fait existe dans sa dimension) =====")
    for nom_fait, fait in (("fait_prelevement", prel), ("fait_depassement", dep)):
        for cle, dim, cle_dim in (("date_key", dates, "date_key"), ("cd_reseau", reseaux, "cd_reseau")):
            manquants = int((~fait[cle].isin(dim[cle_dim])).sum())
            test("R03", f"{nom_fait}.{cle} présent dans sa dimension", manquants == 0, f"{manquants:,} ligne(s) orpheline(s)")
    orphelins = int((~dep["reference_prel"].isin(prel["reference_prel"])).sum())
    test("R03", "chaque dépassement a son prélèvement", orphelins == 0, f"{orphelins:,} orphelin(s)")
    param_inconnus = int((~dep["cd_parametre"].isin(parametres["cd_parametre"])).sum())
    test("R03", "chaque dépassement a son paramètre", param_inconnus == 0, f"{param_inconnus:,} inconnu(s)")

    info("\n===== Règles de conformité =====")
    for nc, mesure in (("nc_bacterio_limite", "mesure_bacterio"), ("nc_chimique_limite", "mesure_chimique"),
                       ("nc_bacterio_reference", "mesure_ref_bacterio"), ("nc_chimique_reference", "mesure_ref_chimique")):
        incoherents = int((prel[nc] & ~prel[mesure]).sum())
        test("R04", f"{nc} seulement si le paramètre a été mesuré", incoherents == 0, f"{incoherents:,} incohérence(s)")
    derog_hors_nc = int((prel["nc_chimique_derogation"] & ~prel["nc_chimique_limite"]).sum())
    test("R04", "dérogation (D) comptée non conforme", derog_hors_nc == 0, f"{derog_hors_nc:,} exception(s)")

    info("\n===== Population (pas de double comptage) =====")
    codes_eau = pont["code_insee"].unique()
    couverture = pd.Series(codes_eau).isin(communes["code_insee"]).mean()
    test("R05", "communes du fichier eau trouvées à l'INSEE (≥ 99 %)", couverture >= 0.99, f"{couverture:.2%}")
    somme_poids = pont.groupby(["annee", "code_insee"])["poids_population"].sum()
    ecarts = int(((somme_poids - 1).abs() > 1e-9).sum())
    test("R06", "les parts de population de chaque commune font 100 %", ecarts == 0, f"{ecarts:,} commune(s) en écart")

    info("\n===== Règles du score =====")
    incoherents = int((reseaux["donnees_suffisantes"] != (reseaux["nb_prelevements"] >= config.MIN_PRELEVEMENTS_SCORE)).sum())
    test("R07", f"réseaux de moins de {config.MIN_PRELEVEMENTS_SCORE} prélèvements marqués « données insuffisantes »",
         incoherents == 0, f"{int((~reseaux['donnees_suffisantes']).sum()):,} réseaux concernés, {incoherents} incohérence(s)")
    sans_region = int(reseaux["region_code"].isna().sum())
    test("R07b", "réseaux sans région (non bloquant)", sans_region == 0, f"{sans_region:,} réseau(x)", bloquant=False)

    info("\n===== Cohérence détail / agrégat (vérification par deux chemins) =====")
    # L'agrégat ne compte que les réseaux dont la région est connue : on compare à périmètre égal
    dep_region = (dep.merge(reseaux[["cd_reseau", "region_code"]], on="cd_reseau")
                  .dropna(subset=["region_code"])
                  # une analyse = prélèvement + paramètre + référence d'analyse + valeur
                  # (un même paramètre peut être analysé deux fois dans un prélèvement)
                  .drop_duplicates(["reference_prel", "cd_parametre", "reference_analyse", "valeur", "region_code"]))
    doubles = int(dep.duplicated(["reference_prel", "cd_parametre", "cd_reseau"]).sum())
    info(f"  [INFO] analyses d'un même paramètre répétées dans un même prélèvement (par réseau) : {doubles:,}")
    test("R08", "dépassements : détail = somme de l'agrégat", len(dep_region) == int(agg["nb_depassements"].sum()),
         f"détail {len(dep_region):,} / agrégat {int(agg['nb_depassements'].sum()):,}")

    # Information (non bloquant) : notre recalcul des dépassements recoupe-t-il la conclusion du ministère ?
    prel_unique = prel.drop_duplicates("reference_prel").set_index("reference_prel")
    dep_familles = dep.merge(parametres, on="cd_parametre").drop_duplicates(["reference_prel", "famille"])
    avec_dep_bact = set(dep_familles.loc[dep_familles["famille"] == "Microbiologie", "reference_prel"])
    avec_dep_chim = set(dep_familles.loc[dep_familles["famille"] != "Microbiologie", "reference_prel"])
    nc_bact = set(prel_unique.index[prel_unique["nc_bacterio_limite"]])
    nc_chim = set(prel_unique.index[prel_unique["nc_chimique_limite"]])
    for libelle, officiel, recalcule in (("bactériologie", nc_bact, avec_dep_bact), ("chimie", nc_chim, avec_dep_chim)):
        commun = len(officiel & recalcule)
        info(f"  [INFO] {libelle} : {len(officiel):,} prélèvements non conformes selon le ministère, "
             f"{len(recalcule):,} avec au moins un dépassement recalculé, {commun:,} en commun "
             f"({commun / max(len(officiel), 1):.1%} des non-conformités officielles retrouvées)")

    info(f"\nBilan : {'TOUS LES TESTS BLOQUANTS SONT OK' if not echecs else 'ÉCHECS : ' + ', '.join(sorted(set(echecs)))}")
    rapport = config.DOSSIER_AUDIT / "tests_qualite.txt"
    rapport.write_text("\n".join(lignes), encoding="utf-8")
    print(f"Rapport écrit dans {rapport}")
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    main()
