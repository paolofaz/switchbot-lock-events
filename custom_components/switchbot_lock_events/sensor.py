"""Optional push-only diagnostic sensor, not an access event or lock state."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .bluetooth_listener import PassiveListener
from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Expose one disabled-by-default diagnostic sensor."""
    async_add_entities([KeypadDebugSensor(entry, entry.runtime_data)])


class KeypadDebugSensor(SensorEntity):
    """Show counts and the latest experimental candidate in Developer Tools."""

    _attr_should_poll = False
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False
    _attr_has_entity_name = True
    _attr_translation_key = "keypad_debug"
    _attr_icon = "mdi:bug-outline"

    def __init__(self, entry: ConfigEntry, listener: PassiveListener) -> None:
        self._listener = listener
        self._attr_unique_id = f"{entry.entry_id}_keypad_debug"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": "SwitchBot Keypad",
            "manufacturer": "SwitchBot",
            "model": "Lock Ultra (passive keypad events)",
        }

    @property
    def native_value(self) -> int:
        """Count received callbacks since integration setup."""
        return self._listener.observer.received

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Compact experimental diagnostics, not confirmed access events."""
        return self._listener.observer.debug_summary()

    async def async_added_to_hass(self) -> None:
        """Subscribe only while this entity is enabled."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self._listener.async_add_listener(self._async_updated)
        )

    @callback
    def _async_updated(self) -> None:
        self.async_write_ha_state()
