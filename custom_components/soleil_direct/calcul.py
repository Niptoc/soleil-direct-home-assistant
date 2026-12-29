"""Soleil direct et créneaux locaux pour Home Assistant."""

import json
import math
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo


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


def signature_fichier(chemin):
    try:
        etat = chemin.stat()
    except FileNotFoundError:
        return None
    return etat.st_mtime_ns, etat.st_size


class LecteurPrevisions:
    """Relit les fichiers seulement s’ils changent et garde les créneaux du jour."""

    def __init__(self, dossier):
        self.dossier = dossier
        self._signature = None
        self._donnees = None
        self._cache = {}

    def lire(self, instant, fuseau_defaut):
        chemin_profil = self.dossier / "profil.json"
        chemin_fenetres = self.dossier / "fenetres.json"
        signature = (signature_fichier(chemin_profil), signature_fichier(chemin_fenetres), fuseau_defaut)
        if signature != self._signature or self._donnees is None:
            # Une erreur de lecture laisse l’ancien état intact : le prochain
            # passage réessaiera.
            profil = charger_profil(chemin_profil)
            fenetres = charger_fenetres(chemin_fenetres)
            zone = ZoneInfo(profil.get("fuseau", fuseau_defaut))
            self._donnees = profil, fenetres, zone
            self._signature = signature
            self._cache = {}
        profil, fenetres, zone = self._donnees
        return previsions(instant, zone, profil, fenetres, self._cache)
