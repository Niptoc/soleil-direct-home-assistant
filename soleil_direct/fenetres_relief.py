"""Horizon propre à chaque fenêtre : relief vu depuis sa position et obstacles proches.

Les fenêtres et les obstacles se placent sur un plan en mètres, centré sur le point
de référence du profil (la position du domicile dans Home Assistant). L’axe Y du
plan pointe vers l’azimut `azimut_axe_y_deg` (le nord par défaut) et l’axe X est
à 90° à sa droite. Les hauteurs se mesurent depuis le sol du point de référence.

Ce calcul a lieu une fois, au lancement de l’application. Il produit pour chaque
fenêtre une table de 720 angles, que le capteur consulte ensuite chaque minute
pour le coût d’une simple lecture.
"""

import math

from calcul import angles_horizon, nombre


NB_AZIMUTS = 720
DECALAGE_MAX_M = 50
DISTANCE_OBSTACLE_MAX_M = 200


def texte(valeur, nom):
    if not isinstance(valeur, str) or not valeur.strip():
        raise ValueError(f"{nom} doit être un texte non vide.")
    return valeur.strip()


def lire_declaration(options):
    """Valide les fenêtres et obstacles déclarés dans les options de l’application."""
    rotation = nombre(options.get("azimut_axe_y_deg", 0), 0, 360, "Azimut de l’axe Y")
    fenetres = []
    for brute in options.get("fenetres") or []:
        if not isinstance(brute, dict):
            raise ValueError("Chaque fenêtre doit être une table de réglages.")
        nom = texte(brute.get("nom"), "Le nom de la fenêtre")
        if any(f["nom"] == nom for f in fenetres):
            raise ValueError(f"Deux fenêtres portent le nom {nom}.")
        fenetre = {
            "nom": nom,
            "azimut_deg": nombre(brute.get("azimut_deg"), 0, 360, f"{nom} : azimut"),
            "x_m": nombre(brute.get("x_m", 0), -DECALAGE_MAX_M, DECALAGE_MAX_M, f"{nom} : x_m"),
            "y_m": nombre(brute.get("y_m", 0), -DECALAGE_MAX_M, DECALAGE_MAX_M, f"{nom} : y_m"),
        }
        if math.hypot(fenetre["x_m"], fenetre["y_m"]) > DECALAGE_MAX_M:
            raise ValueError(f"{nom} : la fenêtre doit rester à moins de {DECALAGE_MAX_M} m du point de référence.")
        if "hauteur_m" in brute:
            fenetre["hauteur_m"] = nombre(brute["hauteur_m"], 0, 150, f"{nom} : hauteur")
        for cle, minimum, maximum in (("demi_angle_deg", 0.1, 90), ("elevation_min_deg", -90, 90),
                                      ("elevation_max_deg", -90, 90)):
            if cle in brute:
                fenetre[cle] = nombre(brute[cle], minimum, maximum, f"{nom} : {cle}")
        if fenetre.get("elevation_min_deg", -90) >= fenetre.get("elevation_max_deg", 90):
            raise ValueError(f"{nom} : l’élévation minimale doit être inférieure à l’élévation maximale.")
        fenetres.append(fenetre)
    obstacles = []
    for brut in options.get("obstacles") or []:
        if not isinstance(brut, dict):
            raise ValueError("Chaque obstacle doit être une table de réglages.")
        nom = texte(brut.get("nom"), "Le nom de l’obstacle")
        limite = DISTANCE_OBSTACLE_MAX_M
        x1, x2 = (nombre(brut.get(c), -limite, limite, f"{nom} : {c}") for c in ("x1_m", "x2_m"))
        y1, y2 = (nombre(brut.get(c), -limite, limite, f"{nom} : {c}") for c in ("y1_m", "y2_m"))
        if x1 == x2 or y1 == y2:
            raise ValueError(f"{nom} : les deux coins doivent former un rectangle.")
        obstacles.append({"nom": nom, "x_min": min(x1, x2), "x_max": max(x1, x2),
                          "y_min": min(y1, y2), "y_max": max(y1, y2),
                          "hauteur_m": nombre(brut.get("hauteur_m"), 0.1, 300, f"{nom} : hauteur")})
    for fenetre in fenetres:
        for obstacle in obstacles:
            if (obstacle["x_min"] <= fenetre["x_m"] <= obstacle["x_max"]
                    and obstacle["y_min"] <= fenetre["y_m"] <= obstacle["y_max"]):
                raise ValueError(f"{fenetre['nom']} se trouve à l’intérieur de l’obstacle {obstacle['nom']}.")
    return fenetres, obstacles, rotation


def plan_vers_terrain(x, y, rotation):
    """Convertit un point du plan en mètres vers l’est et vers le nord."""
    r = math.radians(rotation)
    return x * math.cos(r) + y * math.sin(r), -x * math.sin(r) + y * math.cos(r)


def entree_rectangle(x, y, dx, dy, obstacle):
    """Distance à laquelle un rayon parti de (x, y) entre dans le rectangle, ou None."""
    entree, sortie = 0.0, math.inf
    for origine, direction, bas, haut in ((x, dx, obstacle["x_min"], obstacle["x_max"]),
                                          (y, dy, obstacle["y_min"], obstacle["y_max"])):
        if abs(direction) < 1e-12:
            if not bas <= origine <= haut:
                return None
            continue
        t1, t2 = (bas - origine) / direction, (haut - origine) / direction
        entree, sortie = max(entree, min(t1, t2)), min(sortie, max(t1, t2))
        if entree > sortie:
            return None
    return entree if entree > 0 else None


def horizon_obstacles(x, y, hauteur, obstacles, rotation, nb_azimuts=NB_AZIMUTS):
    """Angle du sommet des obstacles vu depuis la fenêtre, pour chaque azimut.

    Le sommet de chaque obstacle est plat : le point le plus haut dans le ciel est
    donc son bord le plus proche.
    """
    angles = [-90.0] * nb_azimuts
    for index in range(nb_azimuts):
        # Direction du rayon dans le repère du plan.
        theta = math.radians(360 * index / nb_azimuts - rotation)
        dx, dy = math.sin(theta), math.cos(theta)
        for obstacle in obstacles:
            distance = entree_rectangle(x, y, dx, dy, obstacle)
            if distance is not None:
                angle = math.degrees(math.atan2(obstacle["hauteur_m"] - hauteur, distance))
                angles[index] = max(angles[index], angle)
    return angles


def horizons_fenetres(profil, fenetres, obstacles, rotation, horizon_relief):
    """Ajoute à chaque fenêtre son horizon complet.

    `horizon_relief(est_m, nord_m, altitude_m)` calcule le relief vu depuis un point.
    Il n’est appelé que pour les fenêtres décalées ou à une autre hauteur que le point
    de référence : les autres reprennent le profil existant sans recalcul.
    """
    hauteur_reference = profil.get("hauteur_observateur_m", 2)
    sol = profil["altitude_observateur_m"] - hauteur_reference
    resultat = []
    for fenetre in fenetres:
        hauteur = fenetre.get("hauteur_m", hauteur_reference)
        x, y = fenetre["x_m"], fenetre["y_m"]
        if x == 0 and y == 0 and hauteur == hauteur_reference:
            relief = profil["angles_deg"]
        else:
            est, nord = plan_vers_terrain(x, y, rotation)
            relief = horizon_relief(est, nord, sol + hauteur)
        relief = reechantillonner(relief, NB_AZIMUTS)
        proches = horizon_obstacles(x, y, hauteur, obstacles, rotation)
        horizon = [round(max(a, b), 3) for a, b in zip(relief, proches)]
        resultat.append({**fenetre, "hauteur_m": hauteur, "horizon_deg": angles_horizon(horizon, fenetre["nom"])})
    return resultat


def reechantillonner(angles, nombre_cible):
    if len(angles) == nombre_cible:
        return list(angles)
    pas = len(angles) / nombre_cible
    resultat = []
    for index in range(nombre_cible):
        position = index * pas
        bas = int(position)
        fraction = position - bas
        resultat.append(angles[bas] + (angles[(bas + 1) % len(angles)] - angles[bas]) * fraction)
    return resultat
