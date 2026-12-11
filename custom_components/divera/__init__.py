"""DIVERA 24/7 – Home Assistant Integration."""
from __future__ import annotations

from homeassistant.core import HomeAssistant

from .coordinator import DiveraConfigEntry, DiveraCoordinator

PLATFORMS = ["sensor", "binary_sensor"]


async def async_setup_entry(hass: HomeAssistant, entry: DiveraConfigEntry) -> bool:
    """Integration einrichten: initiale Daten laden + WebSocket starten."""
    divera_coordinator = DiveraCoordinator(hass, entry)
    await divera_coordinator.async_restore_activity()

    # Initiale Daten per REST laden (blockiert bis Erfolg oder Fehler)
    await divera_coordinator.async_config_entry_first_refresh()

    # Coordinator speichern, bevor Plattformen initialisiert werden
    entry.runtime_data = divera_coordinator

    # Sensor-Plattform registrieren
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # WebSocket-Loop als Background-Task starten
    await divera_coordinator.async_start_websocket()

    return True


async def async_unload_entry(hass: HomeAssistant, entry: DiveraConfigEntry) -> bool:
    """Integration entladen: WebSocket stoppen + Plattformen entladen."""
    platforms_unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if platforms_unloaded:
        entry.runtime_data.async_stop_websocket()
    return platforms_unloaded
