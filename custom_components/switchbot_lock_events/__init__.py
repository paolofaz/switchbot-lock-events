"""SwitchBot Lock Events: passive keypad events."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .bluetooth_listener import PassiveListener

PLATFORMS = [Platform.SENSOR, Platform.EVENT]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Start one passive listener and forward local entities."""
    listener = PassiveListener()
    entry.runtime_data = listener
    listener.async_start(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload entities; HA then cancels the BLE subscription."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
