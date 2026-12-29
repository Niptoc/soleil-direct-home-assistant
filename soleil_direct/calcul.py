"""Soleil direct et créneaux locaux pour Home Assistant."""

import argparse
import hashlib
import json
import math
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


MINUTE = timedelta(minutes=1)
UTC = timezone.utc
# Rayon apparent du Soleil en degrés. Il éclaire tant que son bord supérieur dépasse :
# c’est aussi la convention des heures de lever et de coucher.
RAYON_SOLEIL = 0.267


def position_solaire(instant, latitude, longitude):
    # Équations du calculateur solaire NOAA, d'après Jean Meeus.
    # https://gml.noaa.gov/grad/solcalc/calcdetails.html
    t = (instant.timestamp() / 86400 + 2440587.5 - 2451545) / 36525
    longitude_moyenne = math.radians((280.46646 + t * (36000.76983 + t * 0.0003032)) % 360)
    anomalie = math.radians(357.52911 + t * (35999.05029 - 0.0001537 * t))
    excentricite = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    centre = (
        math.sin(anomalie) * (1.914602 - t * (0.004817 + 0.000014 * t))
        + math.sin(2 * anomalie) * (0.019993 - 0.000101 * t)
        + math.sin(3 * anomalie) * 0.000289
    )
    noeud = math.radians(125.04 - 1934.136 * t)
    longitude_apparente = longitude_moyenne + math.radians(centre - 0.00569 - 0.00478 * math.sin(noeud))
    secondes = 21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))
    obliquite = math.radians(23 + (26 + secondes / 60) / 60 + 0.00256 * math.cos(noeud))
    declinaison = math.asin(math.sin(obliquite) * math.sin(longitude_apparente))
    y = math.tan(obliquite / 2) ** 2
    equation_du_temps = 4 * math.degrees(
        y * math.sin(2 * longitude_moyenne)
        - 2 * excentricite * math.sin(anomalie)
        + 4 * excentricite * y * math.sin(anomalie) * math.cos(2 * longitude_moyenne)
        - 0.5 * y**2 * math.sin(4 * longitude_moyenne)
        - 1.25 * excentricite**2 * math.sin(2 * anomalie)
    )
    minutes_utc = (instant.timestamp() % 86400) / 60
    angle_horaire = math.radians((minutes_utc + equation_du_temps + 4 * longitude) % 1440 / 4 - 180)
    lat = math.radians(latitude)
    hauteur = math.sin(lat) * math.sin(declinaison) + math.cos(lat) * math.cos(declinaison) * math.cos(angle_horaire)
    elevation = math.degrees(math.asin(max(-1, min(1, hauteur))))
    azimut = (180 + math.degrees(math.atan2(
        math.sin(angle_horaire),
        math.cos(angle_horaire) * math.sin(lat) - math.tan(declinaison) * math.cos(lat),
    ))) % 360
    return azimut, elevation + refraction(elevation)


def refraction(elevation):
    if elevation > 85:
        return 0
    tangente = math.tan(math.radians(elevation))
    if elevation > 5:
        return (58.1 / tangente - 0.07 / tangente**3 + 0.000086 / tangente**5) / 3600
    if elevation >= -0.575:
        return (1735 + elevation * (-518.2 + elevation * (103.4 + elevation * (-12.79 + elevation * 0.711)))) / 3600
    return -20.772 / tangente / 3600


def angle_horizon(azimut, profil):
    position = azimut % 360 * len(profil) / 360
    index = int(position)
    fraction = position - index
    return profil[index] + (profil[(index + 1) % len(profil)] - profil[index]) * fraction


def statuts(instant, profil, fenetres):
    azimut, elevation = position_solaire(instant, profil["latitude"], profil["longitude"])
    horizon = angle_horizon(azimut, profil["angles_deg"])
    bord_haut, bord_bas = elevation + RAYON_SOLEIL, elevation - RAYON_SOLEIL
    soleil_direct = bord_haut > horizon
    expositions = [soleil_direct]
    for fenetre in fenetres:
        ecart = (azimut - fenetre["azimut_deg"] + 180) % 360 - 180
        # Une fenêtre placée par l’application a son propre horizon : relief vu
        # depuis sa position et sa hauteur, et obstacles proches déclarés.
        horizon_fenetre = fenetre.get("horizon_deg")
        visible = bord_haut > angle_horizon(azimut, horizon_fenetre) if horizon_fenetre else soleil_direct
        expositions.append(visible and abs(ecart) < fenetre["demi_angle_deg"]
                           and fenetre["elevation_min_deg"] < bord_haut and bord_bas < fenetre["elevation_max_deg"])
    return expositions, azimut, elevation, horizon


def creneaux_jour(jour, zone, profil, fenetres):
    debut = datetime.combine(jour, time(), zone).astimezone(UTC)
    fin = datetime.combine(jour + timedelta(days=1), time(), zone).astimezone(UTC)
    resultats = [[] for _ in range(1 + len(fenetres))]
    ouvertures = [None] * len(resultats)
    instant = debut
    while instant <= fin:
        actifs = statuts(instant, profil, fenetres)[0] if instant < fin else [False] * len(resultats)
        for index, actif in enumerate(actifs):
            if actif and ouvertures[index] is None:
                ouvertures[index] = instant
            if not actif and ouvertures[index] is not None:
                resultats[index].append((ouvertures[index], instant))
                ouvertures[index] = None
        instant += MINUTE
    return [{
        "minutes": sum(int((fin - debut) / MINUTE) for debut, fin in creneaux),
        "creneaux": [{"debut": debut.astimezone(zone).isoformat(), "fin": fin.astimezone(zone).isoformat()}
                     for debut, fin in creneaux],
    } for creneaux in resultats]


def previsions(instant, zone, profil, fenetres, cache=None):
    # Le cache facultatif conserve les créneaux par jour local. Il doit être
    # vidé quand le profil, les fenêtres ou le fuseau changent.
    jour = instant.astimezone(zone).date()
    if cache is None:
        cache = {}
    for ancien in [cle for cle in cache if cle < jour]:
        del cache[ancien]
    for cle in (jour, jour + timedelta(days=1)):
        if cle not in cache:
            cache[cle] = creneaux_jour(cle, zone, profil, fenetres)
    aujourd_hui = cache[jour]
    demain = cache[jour + timedelta(days=1)]
    actifs, azimut, elevation, horizon = statuts(instant, profil, fenetres)
    return {
        "actif": actifs[0],
        "azimut_deg": round(azimut, 1),
        "elevation_deg": round(elevation, 1),
        "horizon_deg": round(horizon, 1),
        "aujourdhui": aujourd_hui[0],
        "demain": demain[0],
        "fenetres": [{"nom": fenetre["nom"], "actif": actif, "aujourdhui": auj, "demain": dem}
                     for fenetre, actif, auj, dem in zip(fenetres, actifs[1:], aujourd_hui[1:], demain[1:])],
    }


def nombre(valeur, minimum, maximum, nom):
    if (isinstance(valeur, bool) or not isinstance(valeur, (int, float))
            or not math.isfinite(valeur) or not minimum <= valeur <= maximum):
        raise ValueError(f"{nom} doit être un nombre de {minimum} à {maximum}.")
    return valeur


def angles_horizon(angles, nom):
    if not isinstance(angles, list) or len(angles) < 36:
        raise ValueError(f"{nom} doit contenir au moins 36 angles, répartis uniformément à partir du nord.")
    for angle in angles:
        nombre(angle, -90, 90, "Angle d’horizon")
    return angles


def charger_profil(chemin):
    profil = json.loads(chemin.read_text(encoding="utf-8"))
    nombre(profil["latitude"], -89.9, 89.9, "Latitude")
    nombre(profil["longitude"], -180, 180, "Longitude")
    angles_horizon(profil["angles_deg"], "Le profil")
    return profil


def charger_fenetres(chemin):
    if not chemin.exists():
        return []
    donnees = json.loads(chemin.read_text(encoding="utf-8"))
    if not isinstance(donnees, list):
        raise ValueError("fenetres.json doit contenir une liste.")
    fenetres = []
    for fenetre in donnees:
        nom = fenetre["nom"]
        if not isinstance(nom, str) or not nom.strip() or any(f["nom"] == nom for f in fenetres):
            raise ValueError("Chaque fenêtre doit avoir un nom unique et non vide.")
        elevation_min = nombre(fenetre.get("elevation_min_deg", -90), -90, 90, "Élévation minimale")
        elevation_max = nombre(fenetre.get("elevation_max_deg", 90), -90, 90, "Élévation maximale")
        if elevation_min >= elevation_max:
            raise ValueError(f"{nom} : l’élévation minimale doit être inférieure à l’élévation maximale.")
        fenetres.append({
            "nom": nom,
            "azimut_deg": nombre(fenetre["azimut_deg"], 0, 360, "Azimut de la fenêtre"),
            "demi_angle_deg": nombre(fenetre.get("demi_angle_deg", 90), 0.1, 90, "Demi-angle horizontal"),
            "elevation_min_deg": elevation_min,
            "elevation_max_deg": elevation_max,
        })
        if "horizon_deg" in fenetre:
            fenetres[-1]["horizon_deg"] = angles_horizon(fenetre["horizon_deg"], f"L’horizon de {nom}")
    return fenetres


def signature_sources(*chemins):
    empreinte = hashlib.sha256()
    for chemin in chemins:
        empreinte.update(chemin.read_bytes() if chemin.is_file() else b"-")
        empreinte.update(b"\0")
    return empreinte.hexdigest()


def lire_cache(chemin, signature):
    # Les créneaux d’un jour ne changent pas d’une minute à l’autre : le cache
    # évite de les recalculer à chaque exécution du capteur.
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
        if donnees["signature"] == signature:
            return {date.fromisoformat(jour): valeur for jour, valeur in donnees["jours"].items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return {}


def ecrire_cache(chemin, signature, cache):
    contenu = json.dumps({"signature": signature,
                          "jours": {jour.isoformat(): valeur for jour, valeur in cache.items()}},
                         allow_nan=False)
    temporaire = chemin.with_name(chemin.name + ".tmp")
    try:
        temporaire.write_text(contenu, encoding="utf-8")
        temporaire.replace(chemin)
    except OSError:
        temporaire.unlink(missing_ok=True)


def main():
    dossier = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profil", type=Path, default=dossier / "profil.json")
    parser.add_argument("--fenetres", type=Path, default=dossier / "fenetres.json")
    parser.add_argument("--date", type=date.fromisoformat, help="Jour local à simuler, AAAA-MM-JJ.")
    parser.add_argument("--home-assistant", action="store_true", help="Signale une erreur de configuration au capteur.")
    parser.add_argument("--sans-cache", action="store_true", help="Recalcule les créneaux sans lire ni écrire le cache.")
    args = parser.parse_args()
    try:
        profil = charger_profil(args.profil)
        zone = ZoneInfo(profil.get("fuseau", "Europe/Paris"))
        fenetres = charger_fenetres(args.fenetres)
        instant = datetime.combine(args.date, time(12), zone) if args.date else datetime.now(UTC)
        if args.date or args.sans_cache:
            resultat = previsions(instant, zone, profil, fenetres)
        else:
            chemin_cache = args.profil.with_name(".creneaux-cache.json")
            signature = signature_sources(args.profil, args.fenetres) + zone.key
            cache = lire_cache(chemin_cache, signature)
            jours = set(cache)
            resultat = previsions(instant, zone, profil, fenetres, cache)
            if set(cache) != jours:
                ecrire_cache(chemin_cache, signature, cache)
        print(json.dumps(resultat, allow_nan=False))
    except (OSError, KeyError, TypeError, ValueError, ZoneInfoNotFoundError) as erreur:
        if args.home_assistant:
            print(f"Ensoleillement : {erreur}", file=sys.stderr)
            print(json.dumps({"actif": None, "erreur": str(erreur), "aujourdhui": None,
                              "demain": None, "fenetres": [], "azimut_deg": None,
                              "elevation_deg": None, "horizon_deg": None}))
            return
        parser.exit(1, f"Ensoleillement : {erreur}\n")


if __name__ == "__main__":
    main()
