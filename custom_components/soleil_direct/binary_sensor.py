"""Live direct sunlight status."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import SoleilDirectConfigEntry
from .coordinator import SoleilDirectCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SoleilDirectConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the live sunlight sensor."""
    async_add_entities([SoleilDirectBinarySensor(entry.runtime_data, entry.entry_id)])


class SoleilDirectBinarySensor(
    CoordinatorEntity[SoleilDirectCoordinator], BinarySensorEntity
):
    """Report whether the sun is above the terrain horizon."""

    _attr_has_entity_name = True
    _attr_translation_key = "direct_sun"
    _attr_icon = "mdi:weather-sunny"

    def __init__(self, coordinator: SoleilDirectCoordinator, entry_id: str) -> None:
        """Keep the entity identity stable across reloads."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_direct_sun"

    @property
    def is_on(self) -> bool:
        """Return the current sunlight status."""
        return self.coordinator.data["actif"]
