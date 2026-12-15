"""One push-only keypad EventEntity per configured lock."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .bluetooth_listener import PassiveListener
from .const import DOMAIN
from .keypad_events import EVENT_TYPES


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([KeypadEventEntity(entry, entry.runtime_data)])


class KeypadEventEntity(EventEntity):
    """Report experimentally recognized keypad operations, not authentication."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_translation_key = "keypad"
    _attr_event_types = list(EVENT_TYPES)
    _attr_icon = "mdi:lock-smart"

    def __init__(self, entry: ConfigEntry, listener: PassiveListener) -> None:
        self._listener = listener
        self._attr_unique_id = f"{entry.entry_id}_keypad_event"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": "SwitchBot Keypad",
            "manufacturer": "SwitchBot",
            "model": "Lock Ultra (passive keypad events)",
        }

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            self._listener.async_add_event_listener(self._async_keypad_event)
        )

    @callback
    def _async_keypad_event(self, event_type: str) -> None:
        self._trigger_event(event_type)
        self.async_write_ha_state()
