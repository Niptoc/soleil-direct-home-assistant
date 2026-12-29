"""Horizon propre à chaque fenêtre : relief décalé, obstacles et cache du capteur."""

from contextlib import redirect_stderr
from datetime import datetime, timezone
from email.message import Message
import io
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "soleil_direct"))

import calcul  # noqa: E402
import fenetres_relief  # noqa: E402
import profil_relief  # noqa: E402


def grille_crete(rayon=600, pas=10, nord_crete=300, hauteur=50):
    """Terrain plat à 0 m, avec une crête de hauteur fixe au-delà d’une ligne au nord."""
    centre = math.ceil(rayon / pas)
    largeur = 2 * centre + 1
    grille = [0.0] * largeur**2
    for ligne in range(largeur):
        if (centre - ligne) * pas >= nord_crete:
            for colonne in range(largeur):
                grille[ligne * largeur + colonne] = hauteur
    return grille, largeur


class ReliefDecaleTest(unittest.TestCase):
    def setUp(self):
        self.grille, self.largeur = grille_crete()

    def horizon_nord(self, altitude, est=0.0, nord=0.0):
        angles = profil_relief.calculer_horizon(self.grille, self.largeur, 10, 600, 60, altitude, est, nord)
        return angles[0]

    def test_hauteur_et_position_changent_l_angle_de_la_crete(self):
        reference = self.horizon_nord(2)
        self.assertAlmostEqual(reference, math.degrees(math.atan(48 / 300)), delta=0.3)
        self.assertAlmostEqual(self.horizon_nord(10), math.degrees(math.atan(40 / 300)), delta=0.3)
        self.assertAlmostEqual(self.horizon_nord(2, nord=40), math.degrees(math.atan(48 / 260)), delta=0.3)

    def test_sans_decalage_le_calcul_reste_identique(self):
        avant = profil_relief.calculer_horizon(self.grille, self.largeur, 10, 600, 60, 2)
        apres = profil_relief.calculer_horizon(self.grille, self.largeur, 10, 600, 60, 2, 0.0, 0.0)
        self.assertEqual(avant, apres)


class TelechargementTest(unittest.TestCase):
    def telecharger(self, cache, contenu, taille):
        reponse = io.BytesIO(contenu)
        reponse.headers = Message()
        if taille is not None:
            reponse.headers["Content-Length"] = str(taille)
        with (patch.object(profil_relief, "urlopen", return_value=reponse),
              patch.object(profil_relief, "tuiles_copernicus", return_value=["tuile"]),
              redirect_stderr(io.StringIO())):
            return profil_relief.telecharger_copernicus(48.85, 2.35, 1000, cache)

    def test_une_tuile_incomplete_n_est_pas_gardee(self):
        with TemporaryDirectory() as dossier:
            cache = Path(dossier)
            with self.assertRaisesRegex(OSError, "incomplet"):
                self.telecharger(cache, b"abc", 10)
            self.assertEqual(list(cache.iterdir()), [])
            self.assertEqual(self.telecharger(cache, b"abc", 3), [cache / "tuile.tif"])

    def test_sans_taille_annoncee(self):
        with TemporaryDirectory() as dossier:
            self.assertEqual(len(self.telecharger(Path(dossier), b"abc", None)), 1)


class ObstaclesTest(unittest.TestCase):
    def obstacle(self, x1, y1, x2, y2, hauteur):
        _, obstacles, _ = fenetres_relief.lire_declaration({"obstacles": [
            {"nom": "Voisin", "x1_m": x1, "y1_m": y1, "x2_m": x2, "y2_m": y2, "hauteur_m": hauteur}]})
        return obstacles

    def test_angle_du_bord_le_plus_proche(self):
        # Maison voisine de 8 m, dont la façade est à 10 m au sud de la fenêtre.
        obstacles = self.obstacle(-5, -10, 5, -20, 8)
        angles = fenetres_relief.horizon_obstacles(0, 0, 2, obstacles, 0)
        sud = angles[360]
        self.assertAlmostEqual(sud, math.degrees(math.atan(6 / 10)), places=6)
        self.assertEqual(angles[0], -90)  # rien au nord
        self.assertEqual(angles[180], -90)  # rien à l’est

    def test_une_fenetre_plus_haute_voit_par_dessus(self):
        obstacles = self.obstacle(-5, -10, 5, -20, 8)
        self.assertLess(fenetres_relief.horizon_obstacles(0, 0, 10, obstacles, 0)[360], 0)

    def test_rotation_du_plan(self):
        # Axe Y du plan tourné vers l’est : un obstacle à y = +10 se trouve à l’est.
        obstacles = self.obstacle(-5, 10, 5, 20, 8)
        angles = fenetres_relief.horizon_obstacles(0, 0, 2, obstacles, 90)
        self.assertGreater(angles[180], 30)
        self.assertEqual(angles[0], -90)

    def test_declarations_invalides(self):
        for options in (
            {"fenetres": [{"nom": "A", "azimut_deg": 180}, {"nom": "A", "azimut_deg": 90}]},
            {"fenetres": [{"nom": "A", "azimut_deg": 180, "x_m": 40, "y_m": 40}]},
            {"fenetres": [{"nom": "A", "azimut_deg": 180, "elevation_min_deg": 30, "elevation_max_deg": 20}]},
            {"fenetres": [{"nom": "A", "azimut_deg": 180}],
             "obstacles": [{"nom": "B", "x1_m": -1, "y1_m": -1, "x2_m": 1, "y2_m": 1, "hauteur_m": 3}]},
            {"obstacles": [{"nom": "B", "x1_m": 1, "y1_m": -1, "x2_m": 1, "y2_m": 1, "hauteur_m": 3}]},
        ):
            with self.subTest(options=options):
                with self.assertRaises(ValueError):
                    fenetres_relief.lire_declaration(options)


class HorizonsFenetresTest(unittest.TestCase):
    profil = {"latitude": 48.85, "longitude": 2.35, "altitude_observateur_m": 102,
              "angles_deg": [1.0] * 720}

    def test_reutilise_le_profil_sans_recalcul(self):
        fenetres, obstacles, rotation = fenetres_relief.lire_declaration(
            {"fenetres": [{"nom": "Salon", "azimut_deg": 180}]})

        def interdit(*_):
            raise AssertionError("Le relief ne doit pas être recalculé.")

        resultat = fenetres_relief.horizons_fenetres(self.profil, fenetres, obstacles, rotation, interdit)
        self.assertEqual(resultat[0]["horizon_deg"], [1.0] * 720)
        self.assertEqual(resultat[0]["hauteur_m"], 2)

    def test_fenetre_placee_combine_relief_et_obstacle(self):
        fenetres, obstacles, rotation = fenetres_relief.lire_declaration({
            "fenetres": [{"nom": "Chambre", "azimut_deg": 180, "x_m": 3, "y_m": -2, "hauteur_m": 5}],
            "obstacles": [{"nom": "Haie", "x1_m": -20, "y1_m": -12, "x2_m": 20, "y2_m": -13, "hauteur_m": 4}],
        })
        appels = []

        def relief(est, nord, altitude):
            appels.append((round(est, 6), round(nord, 6), altitude))
            return [2.0] * 720

        resultat = fenetres_relief.horizons_fenetres(self.profil, fenetres, obstacles, rotation, relief)
        self.assertEqual(appels, [(3, -2, 105)])
        horizon = resultat[0]["horizon_deg"]
        self.assertEqual(horizon[0], 2.0)  # au nord, seul le relief compte
        self.assertEqual(horizon[360], 2.0)  # la haie de 4 m reste sous la fenêtre à 5 m
        # La même haie masque une fenêtre de rez-de-chaussée.
        fenetres[0]["hauteur_m"] = 1
        bas = fenetres_relief.horizons_fenetres(self.profil, fenetres, obstacles, rotation, relief)
        self.assertAlmostEqual(bas[0]["horizon_deg"][360], math.degrees(math.atan(3 / 10)), places=2)


class CalculFenetresTest(unittest.TestCase):
    def test_horizon_de_fenetre_remplace_le_relief_commun(self):
        profil = {"latitude": 48.85, "longitude": 2.35, "angles_deg": [2] * 360}
        fenetres = [
            {"nom": "Libre", "azimut_deg": 180, "demi_angle_deg": 90,
             "elevation_min_deg": -90, "elevation_max_deg": 90},
            {"nom": "Masquee", "azimut_deg": 180, "demi_angle_deg": 90,
             "elevation_min_deg": -90, "elevation_max_deg": 90, "horizon_deg": [30] * 720},
        ]
        instant = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
        libre, masquee = calcul.previsions(instant, timezone.utc, profil, fenetres)["fenetres"]
        self.assertGreater(libre["aujourdhui"]["minutes"], 0)
        self.assertEqual(masquee["aujourdhui"]["minutes"], 0)

    def test_fichier_genere_est_relu(self):
        with TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "fenetres.json"
            chemin.write_text(json.dumps([{"nom": "A", "azimut_deg": 90, "x_m": 1, "y_m": 2,
                                           "hauteur_m": 4, "horizon_deg": [5] * 720}]), encoding="utf-8")
            fenetre = calcul.charger_fenetres(chemin)[0]
            self.assertEqual(fenetre["horizon_deg"], [5] * 720)
            chemin.write_text(json.dumps([{"nom": "A", "azimut_deg": 90, "horizon_deg": [5] * 10}]),
                              encoding="utf-8")
            with self.assertRaises(ValueError):
                calcul.charger_fenetres(chemin)


class CacheCapteurTest(unittest.TestCase):
    def test_le_second_passage_reutilise_les_creneaux(self):
        with TemporaryDirectory() as dossier:
            dossier = Path(dossier)
            profil = dossier / "profil.json"
            profil.write_text(json.dumps({"latitude": 48.85, "longitude": 2.35, "fuseau": "UTC",
                                          "angles_deg": [2] * 360}), encoding="utf-8")
            commande = [sys.executable, str(ROOT / "soleil_direct/calcul.py"), "--profil", str(profil),
                        "--fenetres", str(dossier / "fenetres.json")]
            premier = json.loads(subprocess.check_output(commande))
            cache = dossier / ".creneaux-cache.json"
            self.assertTrue(cache.is_file())
            contenu = cache.read_bytes()
            second = json.loads(subprocess.check_output(commande))
            self.assertEqual(cache.read_bytes(), contenu)
            self.assertEqual(premier["aujourdhui"], second["aujourdhui"])
            sans_cache = json.loads(subprocess.check_output(commande + ["--sans-cache"]))
            self.assertEqual(sans_cache["aujourdhui"], premier["aujourdhui"])

            # Un profil modifié invalide le cache.
            profil.write_text(json.dumps({"latitude": 48.85, "longitude": 2.35, "fuseau": "UTC",
                                          "angles_deg": [-90] * 360}), encoding="utf-8")
            modifie = json.loads(subprocess.check_output(commande))
            self.assertNotEqual(modifie["aujourdhui"]["minutes"], premier["aujourdhui"]["minutes"])
