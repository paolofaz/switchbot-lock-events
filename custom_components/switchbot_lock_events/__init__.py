"""SwitchBot Lock Events: passive keypad events."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .bluetooth_listener import PassiveListener
from .const import DOMAIN

PLATFORMS = [Platform.EVENT]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Start one passive listener and forward local entities."""
    listener = PassiveListener()
    entry.runtime_data = listener
    listener.async_start(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # Retire only the diagnostic entity created by earlier releases of this entry.
    registry = er.async_get(hass)
    legacy_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_keypad_debug"
    )
    if legacy_id is not None:
        legacy = registry.async_get(legacy_id)
        if legacy is not None and legacy.config_entry_id == entry.entry_id:
            registry.async_remove(legacy_id)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload entities; HA then cancels the BLE subscription."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
