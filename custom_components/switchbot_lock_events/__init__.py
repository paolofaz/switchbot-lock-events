"""SwitchBot Lock Events: passive diagnostics only."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .bluetooth_listener import PassiveListener


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Start one passive subscription, with no entities or services."""
    listener = PassiveListener()
    listener.async_start(hass, entry)
    entry.runtime_data = listener
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """HA runs the registered unload callbacks after successful unload."""
    return True
