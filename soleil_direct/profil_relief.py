"""Construit le profil d’horizon autour d’un point à partir de rasters d’altitude."""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
from array import array
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import urlopen
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from calcul import nombre


RAYON_TERRE = 6_371_000
NODATA = -99999
NB_AZIMUTS = 720
COPERNICUS = "https://copernicus-dem-30m.s3.amazonaws.com"


def tuiles_copernicus(latitude, longitude, distance):
    # Emprise prudente de la grille carrée autour du disque étudié.
    angle = math.sqrt(2) * (distance + 100) / 6_350_000
    demi_lat = math.degrees(angle)
    if abs(latitude) + demi_lat >= 85:
        raise ValueError("Fournir des rasters locaux à cette latitude.")
    demi_lon = math.degrees(math.asin(math.sin(angle) / math.cos(math.radians(latitude))))
    for sud in range(math.floor(latitude - demi_lat), math.floor(latitude + demi_lat) + 1):
        for ouest in range(math.floor(longitude - demi_lon), math.floor(longitude + demi_lon) + 1):
            ouest = (ouest + 180) % 360 - 180
            ns = "N" if sud >= 0 else "S"
            ew = "E" if ouest >= 0 else "W"
            yield f"Copernicus_DSM_COG_10_{ns}{abs(sud):02}_00_{ew}{abs(ouest):03}_00_DEM"


def telecharger_copernicus(latitude, longitude, distance, cache):
    cache.mkdir(parents=True, exist_ok=True)
    fichiers = []
    for tuile in tuiles_copernicus(latitude, longitude, distance):
        fichier = cache / f"{tuile}.tif"
        if not fichier.is_file():
            print(f"Téléchargement de {tuile}", file=sys.stderr)
            try:
                with TemporaryDirectory(dir=cache) as dossier:
                    temporaire = Path(dossier) / fichier.name
                    with urlopen(f"{COPERNICUS}/{tuile}/{tuile}.tif", timeout=90) as reponse:
                        with temporaire.open("wb") as sortie:
                            shutil.copyfileobj(reponse, sortie)
                        attendu = reponse.headers.get("Content-Length")
                    # Une connexion coupée ne lève pas d’erreur : sans ce contrôle,
                    # la tuile incomplète resterait dans le cache.
                    if attendu is not None and temporaire.stat().st_size != int(attendu):
                        raise OSError(f"Téléchargement incomplet de {tuile}. Relancer le calcul.")
                    temporaire.replace(fichier)
            except HTTPError as erreur:
                if erreur.code not in (403, 404):
                    raise
                print(f"Tuile indisponible : {tuile}", file=sys.stderr)
                continue
        fichiers.append(fichier)
    if not fichiers:
        raise ValueError("Aucune tuile Copernicus accessible. Fournir des rasters locaux couvrant la zone.")
    return fichiers


def lire_grille(grille, largeur):
    entete = grille.with_suffix(".hdr").read_text(encoding="ascii")
    champs = dict(tuple(partie.strip().lower() for partie in ligne.split("=", 1))
                  for ligne in entete.splitlines() if "=" in ligne)
    attendus = {"samples": str(largeur), "lines": str(largeur), "bands": "1", "header offset": "0", "data type": "4"}
    if any(champs.get(cle) != attendu for cle, attendu in attendus.items()):
        raise ValueError("Format de grille GDAL inattendu (ENVI Float32 à une bande attendu).")
    if champs.get("byte order") not in ("0", "1") or grille.stat().st_size != 4 * largeur**2:
        raise ValueError("Grille GDAL incomplète ou ordre d’octets inconnu.")
    valeurs = array("f")
    with grille.open("rb") as fichier:
        valeurs.fromfile(fichier, largeur**2)
    if (champs["byte order"] == "0") != (sys.byteorder == "little"):
        valeurs.byteswap()
    return valeurs


def projeter(fichiers, latitude, longitude, rayon, pas):
    centre = math.ceil(rayon / pas)
    largeur = centre * 2 + 1
    if largeur > 5001:
        raise ValueError("Grille trop grande. Augmenter --pas-m ou réduire --rayon-km.")
    bord = largeur * pas / 2
    projection = f"+proj=aeqd +lat_0={latitude} +lon_0={longitude} +datum=WGS84 +units=m +no_defs +type=crs"
    gdalwarp = shutil.which("gdalwarp")
    if not gdalwarp:
        raise ValueError("gdalwarp est introuvable. Installer gdal-bin sur Ubuntu.")
    with TemporaryDirectory() as dossier:
        grille = Path(dossier) / "relief.dat"
        commande = [gdalwarp, "-q", "-of", "ENVI", "-ot", "Float32", "-r", "bilinear",
                    "-t_srs", projection, "-te", str(-bord), str(-bord), str(bord), str(bord),
                    "-ts", str(largeur), str(largeur), "-dstnodata", str(NODATA)]
        subprocess.run(commande + [str(f.resolve()) for f in fichiers] + [str(grille)],
                       env={**os.environ, "PROJ_NETWORK": "OFF"}, check=True)
        return lire_grille(grille, largeur), largeur


def calculer_horizon(grille, largeur, pas, rayon, distance_min, altitude, est_m=0.0, nord_m=0.0):
    # est_m et nord_m décalent l’observateur par rapport au centre de la grille,
    # pour une fenêtre placée ailleurs qu’au point de référence. La zone exclue
    # reste centrée sur ce point : elle contient la maison elle-même.
    centre = largeur // 2
    decalage = math.hypot(est_m, nord_m)
    portee = rayon - decalage
    premier = max(pas / 2, distance_min)
    if decalage:
        premier = max(pas / 2, distance_min - decalage)
    if portee <= premier:
        raise ValueError("Fenêtre trop éloignée du centre de la grille de relief.")
    distances = [premier + n * pas / 2 for n in range(int((portee - premier) / (pas / 2)) + 1)]
    if distances[-1] < portee:
        distances.append(portee)
    courbures = [d**2 / (2 * RAYON_TERRE) for d in distances]
    exclusion = distance_min**2
    ligne_0, colonne_0 = centre - nord_m / pas, centre + est_m / pas
    angles = []
    lacunes = []
    for index in range(NB_AZIMUTS):
        azimut = 360 * index / NB_AZIMUTS
        theta = math.radians(azimut)
        nord, est = math.cos(theta) / pas, math.sin(theta) / pas
        pente = -math.inf
        for d, courbure in zip(distances, courbures):
            if decalage and (est_m + est * pas * d)**2 + (nord_m + nord * pas * d)**2 < exclusion:
                continue
            ligne = round(ligne_0 - nord * d)
            colonne = round(colonne_0 + est * d)
            z = grille[ligne * largeur + colonne]
            if z == NODATA or not math.isfinite(z):
                lacunes.append(azimut)
                break
            pente = max(pente, (z - altitude - courbure) / d)
        angles.append(round(math.degrees(math.atan(pente)), 3))
    if lacunes:
        raise ValueError(f"Relief incomplet pour {len(lacunes)} directions, dont {lacunes[0]}° depuis le nord. "
                         "Ajouter des tuiles ou réduire le rayon si les crêtes utiles restent couvertes.")
    return angles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--latitude", type=float, required=True)
    parser.add_argument("--longitude", type=float, required=True)
    parser.add_argument("--altitude-sol", type=float, help="Altitude du sol en mètres, dans le référentiel du raster.")
    parser.add_argument("--hauteur", type=float, default=2, help="Hauteur du point au-dessus du sol, en mètres (2 par défaut).")
    parser.add_argument("--rayon-km", type=float, default=40)
    parser.add_argument("--pas-m", type=float, default=30, help="Taille du pixel de calcul en mètres (30 par défaut).")
    parser.add_argument("--distance-min-m", type=float, help="Distance ignorée autour de la maison (Copernicus : 60 m par défaut).")
    parser.add_argument("--fuseau", default="Europe/Paris")
    parser.add_argument("--sortie", type=Path, default=Path(__file__).resolve().with_name("profil.json"))
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument("--mnt", type=Path, nargs="+", help="Fichiers locaux GeoTIFF ou ASCII Grid.")
    sources.add_argument("--copernicus-cache", type=Path, help="Télécharge une fois les tuiles publiques GLO-30 manquantes.")
    args = parser.parse_args()
    try:
        latitude = nombre(args.latitude, -89.9, 89.9, "Latitude")
        longitude = nombre(args.longitude, -180, 180, "Longitude")
        hauteur = nombre(args.hauteur, 0, 200, "Hauteur")
        rayon = 1000 * nombre(args.rayon_km, 0.1, 100, "Rayon en kilomètres")
        pas = nombre(args.pas_m, 1, rayon, "Pas en mètres")
        ZoneInfo(args.fuseau)
        distance_min = args.distance_min_m
        if distance_min is None:
            distance_min = 60 if args.copernicus_cache else 0
        nombre(distance_min, 0, rayon, "Distance minimale en mètres")
        altitude_sol = args.altitude_sol
        if altitude_sol is not None:
            nombre(altitude_sol, -500, 9000, "Altitude du sol")
        fichiers = args.mnt
        if fichiers:
            for fichier in fichiers:
                if not fichier.is_file() or fichier.suffix.lower() not in (".asc", ".tif", ".tiff"):
                    raise ValueError(f"Raster local .tif, .tiff ou .asc introuvable : {fichier}")
        else:
            if altitude_sol is None:
                raise ValueError("Avec Copernicus, indiquer l’altitude du sol pour éviter d’utiliser la hauteur du toit.")
            fichiers = telecharger_copernicus(latitude, longitude, rayon, args.copernicus_cache)
        grille, largeur = projeter(fichiers, latitude, longitude, rayon, pas)
        if altitude_sol is None:
            altitude_sol = grille[len(grille) // 2]
            if altitude_sol == NODATA or not math.isfinite(altitude_sol):
                raise ValueError("Altitude du sol absente au point de la maison.")
        altitude = altitude_sol + hauteur
        angles = calculer_horizon(grille, largeur, pas, rayon, distance_min, altitude)
        profil = {"latitude": latitude, "longitude": longitude, "fuseau": args.fuseau,
                  "altitude_observateur_m": round(altitude, 2), "rayon_km": args.rayon_km, "pas_m": pas,
                  "distance_min_m": distance_min, "angles_deg": angles}
        with TemporaryDirectory(dir=args.sortie.parent) as dossier:
            temporaire = Path(dossier) / args.sortie.name
            temporaire.write_text(json.dumps(profil, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
            temporaire.replace(args.sortie)
        print(f"Profil généré : {len(angles)} directions.")
    except (OSError, EOFError, ValueError, subprocess.CalledProcessError, ZoneInfoNotFoundError) as erreur:
        parser.exit(1, f"Profil de relief : {erreur}\n")


if __name__ == "__main__":
    main()
