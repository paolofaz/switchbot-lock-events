"""Privacy-minimized config-entry diagnostics."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict:
    """Return only aggregates, never the entry, address or raw advertisement."""
    return {
        "stage": "0.1.0-dev.1",
        "mode": "passive_diagnostics_only",
        **entry.runtime_data.observer.diagnostics(),
    }
