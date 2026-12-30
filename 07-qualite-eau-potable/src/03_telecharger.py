"""
03_telecharger.py — Ingestion : téléchargement et décompression des données brutes.

Ce que fait le script, pour chaque année demandée :
  1. demande à l'API de data.gouv.fr l'adresse actuelle du fichier « dis-<année>-dept.zip »
     (l'adresse change à chaque mise à jour, on ne l'écrit donc jamais en dur) ;
  2. télécharge le ZIP dans raw/zip/, sauf s'il est déjà là avec la bonne taille ;
  3. vérifie le fichier (empreinte sha1 si l'API la fournit, puis intégrité du ZIP) ;
  4. décompresse dans raw/<année>/, sauf si c'est déjà fait ;
  5. note tout dans raw/manifeste_telechargements.csv (le « bon de livraison »).

Relancer le script ne refait que ce qui manque (il est « idempotent »).

Usage (depuis le dossier 07-qualite-eau-potable) :
    python src/03_telecharger.py                       # années de config.ANNEES
    python src/03_telecharger.py --annees 2025         # une seule année
    python src/03_telecharger.py --forcer              # tout retélécharger
"""

import argparse
import csv
import hashlib
import json
import shutil
import sys
import time
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

import config

ENTETES_HTTP = {"User-Agent": "projet-portfolio-07-qualite-eau (usage pedagogique)"}
TAILLE_BLOC = 1024 * 1024  # 1 Mo
MARQUEUR_EXTRACTION = "_extraction_ok.txt"


def lire_ressources_api():
    """Retourne la liste des fichiers du jeu de données, telle que décrite par l'API."""
    requete = urllib.request.Request(config.API_DATASET, headers=ENTETES_HTTP)
    with urllib.request.urlopen(requete, timeout=60) as reponse:
        donnees = json.load(reponse)
    return donnees["resources"]


def trouver_ressource(ressources, annee):
    nom_attendu = config.MODELE_NOM_RESSOURCE.format(annee=annee)
    for ressource in ressources:
        if ressource.get("title") == nom_attendu:
            return ressource
    noms = sorted(r.get("title", "?") for r in ressources)
    raise SystemExit(f"[ERREUR] {nom_attendu} introuvable sur data.gouv.fr. Fichiers disponibles : {noms}")


def sha1_fichier(chemin):
    empreinte = hashlib.sha1()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(TAILLE_BLOC), b""):
            empreinte.update(bloc)
    return empreinte.hexdigest()


def telecharger(url, destination, taille_attendue):
    """Télécharge dans un fichier .part, puis le renomme : jamais de fichier à moitié écrit."""
    temporaire = destination.with_suffix(destination.suffix + ".part")
    requete = urllib.request.Request(url, headers=ENTETES_HTTP)
    debut = time.time()
    recu = 0
    prochain_affichage = 50 * TAILLE_BLOC
    with urllib.request.urlopen(requete, timeout=120) as reponse, open(temporaire, "wb") as sortie:
        for bloc in iter(lambda: reponse.read(TAILLE_BLOC), b""):
            sortie.write(bloc)
            recu += len(bloc)
            if recu >= prochain_affichage:
                pourcentage = f"{recu / taille_attendue:.0%}" if taille_attendue else "?"
                print(f"      {recu / 1e6:,.0f} Mo reçus ({pourcentage})")
                prochain_affichage += 50 * TAILLE_BLOC
    temporaire.replace(destination)
    duree = time.time() - debut
    print(f"      terminé : {recu / 1e6:,.0f} Mo en {duree:,.0f} s")


def verifier(chemin_zip, ressource):
    taille_attendue = ressource.get("filesize")
    taille_reelle = chemin_zip.stat().st_size
    if taille_attendue and taille_reelle != taille_attendue:
        raise SystemExit(f"[ERREUR] {chemin_zip.name} : {taille_reelle} octets reçus, {taille_attendue} attendus.")

    somme = ressource.get("checksum") or {}
    if somme.get("type") == "sha1" and somme.get("value"):
        print("      contrôle de l'empreinte sha1…")
        if sha1_fichier(chemin_zip) != somme["value"]:
            raise SystemExit(f"[ERREUR] {chemin_zip.name} : empreinte sha1 différente de celle publiée.")
        print("      empreinte sha1 conforme")
    else:
        print("      pas d'empreinte publiée : contrôle sur la taille et l'intégrité du ZIP uniquement")

    with zipfile.ZipFile(chemin_zip) as archive:
        fichier_abime = archive.testzip()
    if fichier_abime:
        raise SystemExit(f"[ERREUR] {chemin_zip.name} : fichier abîmé dans l'archive ({fichier_abime}).")
    print("      intégrité du ZIP conforme")


def decompresser(chemin_zip, dossier_annee, forcer):
    marqueur = dossier_annee / MARQUEUR_EXTRACTION
    if marqueur.exists() and not forcer:
        print(f"   déjà décompressé dans {dossier_annee}")
    else:
        if dossier_annee.exists():
            shutil.rmtree(dossier_annee)
        dossier_annee.mkdir(parents=True)
        print(f"   décompression dans {dossier_annee}…")
        with zipfile.ZipFile(chemin_zip) as archive:
            archive.extractall(dossier_annee)
        marqueur.write_text(f"Extraction terminée le {datetime.now():%Y-%m-%d %H:%M}\n", encoding="utf-8")

    fichiers = [f for f in dossier_annee.rglob("*") if f.is_file() and f.name != MARQUEUR_EXTRACTION]
    taille = sum(f.stat().st_size for f in fichiers)
    return len(fichiers), taille


def ecrire_manifeste(lignes):
    nouveau = not config.MANIFESTE_TELECHARGEMENTS.exists()
    with open(config.MANIFESTE_TELECHARGEMENTS, "a", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(lignes[0].keys()), delimiter=";")
        if nouveau:
            ecrivain.writeheader()
        ecrivain.writerows(lignes)


def main():
    parser = argparse.ArgumentParser(description="Télécharge et décompresse les données du contrôle sanitaire.")
    parser.add_argument("--annees", type=int, nargs="+", default=config.ANNEES)
    parser.add_argument("--forcer", action="store_true", help="retélécharger et redécompresser même si c'est déjà fait")
    args = parser.parse_args()

    config.DOSSIER_ZIP.mkdir(parents=True, exist_ok=True)
    espace_libre = shutil.disk_usage(config.RACINE_DONNEES).free
    print(f"Dossier des données : {config.RACINE_DONNEES}  (espace libre : {espace_libre / 1e9:,.1f} Go)")
    if espace_libre < 3e9 * len(args.annees):
        print("[ATTENTION] Prévoir environ 2,5 Go par année (ZIP + fichiers décompressés).")

    print("Lecture de la liste des fichiers sur data.gouv.fr…")
    ressources = lire_ressources_api()

    lignes_manifeste = []
    for annee in args.annees:
        ressource = trouver_ressource(ressources, annee)
        nom = ressource["title"]
        chemin_zip = config.DOSSIER_ZIP / nom
        print(f"\n== {annee} : {nom} ({ressource.get('filesize', 0) / 1e6:,.0f} Mo, "
              f"mis à jour le {ressource.get('last_modified', '?')[:10]})")

        deja_la = chemin_zip.exists() and chemin_zip.stat().st_size == ressource.get("filesize")
        if deja_la and not args.forcer:
            print("   ZIP déjà présent et complet : pas de nouveau téléchargement")
        else:
            print("   téléchargement…")
            telecharger(ressource["url"], chemin_zip, ressource.get("filesize"))
        verifier(chemin_zip, ressource)

        nb_fichiers, taille_extraite = decompresser(chemin_zip, config.DOSSIER_RAW / str(annee), args.forcer)
        print(f"   {nb_fichiers} fichiers, {taille_extraite / 1e9:,.2f} Go décompressés")

        lignes_manifeste.append({
            "date_execution": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "annee": annee,
            "fichier": nom,
            "url": ressource["url"],
            "taille_zip_octets": chemin_zip.stat().st_size,
            "maj_source": ressource.get("last_modified", ""),
            "nb_fichiers_extraits": nb_fichiers,
            "taille_extraite_octets": taille_extraite,
        })

    ecrire_manifeste(lignes_manifeste)
    print(f"\nRésumé :")
    for ligne in lignes_manifeste:
        print(f"   {ligne['annee']} : {ligne['nb_fichiers_extraits']} fichiers, "
              f"{ligne['taille_extraite_octets'] / 1e9:,.2f} Go")
    print(f"Manifeste mis à jour : {config.MANIFESTE_TELECHARGEMENTS}")


if __name__ == "__main__":
    sys.exit(main())
