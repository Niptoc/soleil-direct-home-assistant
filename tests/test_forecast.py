"""Check that the integration retains the forecasts of the existing add-on."""

from datetime import datetime, timedelta, timezone
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]


def load_calculator(name, path):
    """Import a standalone calculator without starting Home Assistant."""
    spec = spec_from_file_location(name, ROOT / path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


legacy = load_calculator("legacy_calculator", "soleil_direct/calcul.py")
integration = load_calculator(
    "integration_calculator", "custom_components/soleil_direct/calcul.py"
)


class ForecastTest(unittest.TestCase):
    def test_matches_existing_add_on(self):
        profile = {
            "latitude": 48.85,
            "longitude": 2.35,
            "angles_deg": [3] * 180 + [15] * 180,
        }
        windows = [{
            "nom": "Salon",
            "azimut_deg": 180,
            "demi_angle_deg": 64,
            "elevation_min_deg": 10,
            "elevation_max_deg": 60,
        }]
        for instant in (
            datetime(2026, 6, 21, 13, tzinfo=timezone.utc),
            datetime(2026, 12, 21, 23, 59, tzinfo=timezone.utc),
        ):
            with self.subTest(instant=instant):
                expected = legacy.previsions(instant, timezone.utc, profile, windows)
                actual = integration.previsions(instant, timezone.utc, profile, windows)
                self.assertEqual(expected, actual)

    def test_sun_shines_until_its_upper_edge_sets(self):
        # Paris on 21 December with a flat horizon: 08:41 to 16:56 local time
        # according to the usual definition of sunrise and sunset. With the
        # center of the sun, the day would start at 08:44.
        profile = {"latitude": 48.85, "longitude": 2.35, "angles_deg": [0] * 36}
        paris = timezone(timedelta(hours=1))
        instant = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
        for calculator in (legacy, integration):
            slot, = calculator.previsions(instant, paris, profile, [])["aujourdhui"]["creneaux"]
            for key, expected in (("debut", "08:41"), ("fin", "16:56")):
                gap = datetime.fromisoformat(slot[key]) - datetime.fromisoformat(f"2026-12-21T{expected}:00+01:00")
                self.assertLessEqual(abs(gap), timedelta(minutes=2), slot)

    def test_uses_local_day_and_handles_daylight_saving(self):
        try:
            zone = ZoneInfo("Europe/Paris")
        except KeyError:
            self.skipTest("The system timezone database is unavailable")
        profile = {"latitude": 48.85, "longitude": 2.35, "angles_deg": [-90] * 36}
        for timestamp, minutes in (
            ("2026-03-28T23:30:00+00:00", 23 * 60),
            ("2026-10-24T22:30:00+00:00", 25 * 60),
        ):
            with self.subTest(timestamp=timestamp):
                forecast = integration.previsions(
                    datetime.fromisoformat(timestamp), zone, profile, []
                )
                self.assertEqual(forecast["aujourdhui"]["minutes"], minutes)
                self.assertEqual(forecast["demain"]["minutes"], 24 * 60)

    def test_existing_profile_and_optional_windows(self):
        with TemporaryDirectory() as directory:
            profile_path = Path(directory) / "profil.json"
            windows_path = Path(directory) / "fenetres.json"
            profile = {
                "latitude": 48.85,
                "longitude": 2.35,
                "angles_deg": [5] * 360,
                "fuseau": "Europe/Paris",
            }
            profile_path.write_text(json.dumps(profile), encoding="utf-8")
            self.assertEqual(integration.charger_profil(profile_path), profile)
            self.assertEqual(integration.charger_fenetres(windows_path), [])

            profile["angles_deg"] = [0] * 12
            profile_path.write_text(json.dumps(profile), encoding="utf-8")
            with self.assertRaises(ValueError):
                integration.charger_profil(profile_path)

    def test_cache_returns_same_forecast_and_drops_past_days(self):
        profile = {"latitude": 48.85, "longitude": 2.35, "angles_deg": [3] * 360}
        cache = {}
        instant = datetime(2026, 6, 21, 13, tzinfo=timezone.utc)
        for minutes in (0, 1, 24 * 60):
            moment = instant + timedelta(minutes=minutes)
            with self.subTest(moment=moment):
                self.assertEqual(
                    integration.previsions(moment, timezone.utc, profile, [], cache),
                    integration.previsions(moment, timezone.utc, profile, []),
                )
        self.assertEqual(
            sorted(cache), [instant.date() + timedelta(days=1), instant.date() + timedelta(days=2)]
        )

    def test_reader_reloads_only_changed_files(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            profile = {"latitude": 48.85, "longitude": 2.35, "angles_deg": [3] * 360}
            (path / "profil.json").write_text(json.dumps(profile), encoding="utf-8")
            reader = integration.LecteurPrevisions(path)
            instant = datetime(2026, 6, 21, 13, tzinfo=timezone.utc)
            first = reader.lire(instant, "UTC")
            self.assertEqual(first["fenetres"], [])
            cached = reader._cache[instant.date()]
            reader.lire(instant + timedelta(minutes=1), "UTC")
            self.assertIs(reader._cache[instant.date()], cached)

            windows = [{"nom": "Salon", "azimut_deg": 180}]
            (path / "fenetres.json").write_text(json.dumps(windows), encoding="utf-8")
            second = reader.lire(instant, "UTC")
            self.assertEqual([w["nom"] for w in second["fenetres"]], ["Salon"])
            self.assertIsNot(reader._cache[instant.date()], cached)

            (path / "profil.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(KeyError):
                reader.lire(instant, "UTC")

    def test_minimum_elevation_hides_low_sun(self):
        profile = {"latitude": 48.85, "longitude": 2.35, "angles_deg": [2] * 360}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "fenetres.json"
            path.write_text(json.dumps([
                {"nom": "Libre", "azimut_deg": 180},
                {"nom": "Voisin", "azimut_deg": 180, "elevation_min_deg": 20},
            ]), encoding="utf-8")
            windows = integration.charger_fenetres(path)
            self.assertEqual(windows[0]["elevation_min_deg"], -90)

            instant = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
            free, blocked = integration.previsions(instant, timezone.utc, profile, windows)["fenetres"]
            # Au solstice d’hiver à Paris, le soleil culmine vers 18° :
            # un obstacle à 20° le masque toute la journée.
            self.assertGreater(free["aujourdhui"]["minutes"], 0)
            self.assertEqual(blocked["aujourdhui"]["minutes"], 0)

            for bad in ({"elevation_min_deg": 40, "elevation_max_deg": 40},
                        {"elevation_min_deg": 95}):
                with self.subTest(bad=bad):
                    path.write_text(json.dumps([{"nom": "A", "azimut_deg": 0, **bad}]), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        integration.charger_fenetres(path)
                    with self.assertRaises(ValueError):
                        legacy.charger_fenetres(path)
