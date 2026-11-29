"""Check that the integration retains the forecasts of the existing add-on."""

from datetime import datetime, timezone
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
