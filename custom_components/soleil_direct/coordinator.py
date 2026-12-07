"""Refresh the local forecast for all Soleil direct entities."""

from datetime import datetime, timedelta
import logging
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .calcul import LecteurPrevisions, charger_fenetres, charger_profil, previsions
from .const import DOMAIN, PROFILE_DIRECTORY

_LOGGER = logging.getLogger(__name__)
PROFILE_ERRORS = (OSError, KeyError, TypeError, ValueError)


def read_forecast(
    directory: Path, default_time_zone: str, instant: datetime | None = None
) -> dict[str, Any]:
    """Read the local profile and return the next two days of sunlight."""
    profile = charger_profil(directory / "profil.json")
    windows = charger_fenetres(directory / "fenetres.json")
    zone = ZoneInfo(profile.get("fuseau", default_time_zone))
    return previsions(instant or dt_util.utcnow(), zone, profile, windows)


class SoleilDirectCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Share the same forecast between all entities."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Set up periodic updates."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(minutes=1),
        )
        self.directory = Path(hass.config.path(PROFILE_DIRECTORY))
        # Files are read again only when they change, and the daily time
        # slots are computed once per local day.
        self._reader = LecteurPrevisions(self.directory)

    async def _async_update_data(self) -> dict[str, Any]:
        """Refresh data without blocking the event loop."""
        try:
            return await self.hass.async_add_executor_job(
                self._reader.lire, dt_util.utcnow(), self.hass.config.time_zone
            )
        except PROFILE_ERRORS as err:
            raise UpdateFailed(f"Soleil direct: {err}") from err
