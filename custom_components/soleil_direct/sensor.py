"""Forecast summary and daily sunlight totals."""

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import SoleilDirectConfigEntry
from .coordinator import SoleilDirectCoordinator


@dataclass(frozen=True, kw_only=True)
class SoleilDirectSensorDescription(SensorEntityDescription):
    """Map a sensor to a section of the forecast."""

    day: str | None = None


SENSORS = (
    SoleilDirectSensorDescription(
        key="forecast",
        translation_key="forecast",
        device_class=SensorDeviceClass.ENUM,
        options=["soleil", "ombre"],
    ),
    SoleilDirectSensorDescription(
        key="today",
        translation_key="today",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        day="aujourdhui",
    ),
    SoleilDirectSensorDescription(
        key="tomorrow",
        translation_key="tomorrow",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        day="demain",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SoleilDirectConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Expose forecast entities from the coordinator."""
    async_add_entities(
        SoleilDirectSensor(entry.runtime_data, entry.entry_id, description)
        for description in SENSORS
    )


class SoleilDirectSensor(CoordinatorEntity[SoleilDirectCoordinator], SensorEntity):
    """Represent the summary or the estimated minutes for one day."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:weather-sunny"
    # The sun position changes every minute: recording it would store a new
    # attribute row, with every time slot, each minute.
    _unrecorded_attributes = frozenset({"azimut_deg", "elevation_deg", "horizon_deg"})
    entity_description: SoleilDirectSensorDescription

    def __init__(
        self,
        coordinator: SoleilDirectCoordinator,
        entry_id: str,
        description: SoleilDirectSensorDescription,
    ) -> None:
        """Associate this entity with a forecast field."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry_id}_{description.key}"

    @property
    def native_value(self) -> int | str:
        """Return the current status or the daily duration in minutes."""
        forecast = self.coordinator.data
        if self.entity_description.day is None:
            return "soleil" if forecast["actif"] else "ombre"
        return forecast[self.entity_description.day]["minutes"]

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose the existing Lovelace data format on the summary entity."""
        if self.entity_description.day is not None:
            return None
        return {
            key: self.coordinator.data[key]
            for key in (
                "aujourdhui",
                "demain",
                "fenetres",
                "azimut_deg",
                "elevation_deg",
                "horizon_deg",
            )
        }
