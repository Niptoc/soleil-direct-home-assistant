"""Home Assistant integration for terrain-aware sunlight forecasts."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import SoleilDirectCoordinator

type SoleilDirectConfigEntry = ConfigEntry[SoleilDirectCoordinator]

PLATFORMS = (Platform.BINARY_SENSOR, Platform.SENSOR)


async def async_setup_entry(
    hass: HomeAssistant, entry: SoleilDirectConfigEntry
) -> bool:
    """Start the coordinator and register the entities."""
    coordinator = SoleilDirectCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: SoleilDirectConfigEntry
) -> bool:
    """Unload all entities created by the entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
