"""DIVERA 24/7 sensor entity."""
from __future__ import annotations

from datetime import datetime, timezone

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import DiveraConfigEntry, DiveraCoordinator
from .entity import DiveraEntity
from .formatted_alarm_sensor import _get_formatted_alarm_message

SENSORS = (
    SensorEntityDescription(key="title", translation_key="title"),
    SensorEntityDescription(key="text", translation_key="text"),
    SensorEntityDescription(key="address", translation_key="address"),
    SensorEntityDescription(key="id", translation_key="id"),
    SensorEntityDescription(key="date", translation_key="date", device_class=SensorDeviceClass.TIMESTAMP),
    SensorEntityDescription(key="lat", translation_key="lat"),
    SensorEntityDescription(key="lng", translation_key="lng"),
    SensorEntityDescription(key="vehicles", translation_key="vehicles"),
    SensorEntityDescription(key="formatted_alarm_message", translation_key="formatted_alarm_message"),
)


async def async_setup_entry(
        hass: HomeAssistant,
        entry: DiveraConfigEntry,
        async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([
        DiveraSensor(coordinator, entry, description)
        for description in SENSORS
    ])


class DiveraSensor(DiveraEntity, SensorEntity):
    """A typed view of one field of the latest alarm."""

    def __init__(
            self,
            coordinator: DiveraCoordinator,
            entry: ConfigEntry,
            description: SensorEntityDescription,
    ) -> None:
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> str | int | float | datetime | None:
        alarm = self.coordinator.data
        if alarm is None:
            return None
        key = self.entity_description.key

        if key == "formatted_alarm_message":
            message = _get_formatted_alarm_message(alarm)
            if message is None:
                return ""
            return message[:255]

        value = alarm.get(key)
        if value is None:
            return None
        if key == "date":
            try:
                return datetime.fromtimestamp(float(value), tz=timezone.utc)
            except (TypeError, ValueError, OverflowError, OSError):
                return None
        if key in ("lat", "lng"):
            try:
                number = float(value)
                limit = 90 if key == "lat" else 180
                return number if -limit <= number <= limit else None
            except (TypeError, ValueError, OverflowError):
                return None
        if key == "vehicles":
            return len(value) if isinstance(value, (list, dict)) else None
        return str(value)[:255]

    @property
    def extra_state_attributes(self) -> dict:
        alarm = self.coordinator.data or {}
        key = self.entity_description.key
        if key == "text" and alarm.get(key) is not None:
            return {"full_description": alarm[key]}
        if key == "vehicles" and isinstance(alarm.get(key), (list, dict)):
            return {"vehicles": alarm[key]}
        return {}
