"""Privacy-minimized config-entry diagnostics."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict:
    """Return sanitized counts and trace, never address or raw advertisement."""
    return {
        "stage": "1.2.0",
        "mode": "passive_keypad_events",
        "delivered_events": entry.runtime_data.delivered_events,
        **entry.runtime_data.observer.diagnostics(),
    }
