"""User-initiated discovery from existing local HA metadata."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components import bluetooth
from homeassistant.const import CONF_ADDRESS, CONF_MAC, CONF_SENSOR_TYPE
from homeassistant.data_entry_flow import FlowResult

from .const import DOMAIN
from .observer import is_lock_ultra, native_lock_ultra_address


class SwitchBotLockEventsConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Select an observed Lock Ultra; no active discovery or pairing."""

    VERSION = 1

    def _cached_devices(self) -> dict[str, str]:
        """Read native config metadata and cached model markers; no radio work."""
        devices = {}
        configured = {
            entry.unique_id for entry in self._async_current_entries()
        }
        # The native integration already identified the device during setup.
        # Read only model and address, never its credentials or runtime object.
        for entry in self.hass.config_entries.async_entries("switchbot"):
            address = native_lock_ultra_address(
                entry.data.get(CONF_SENSOR_TYPE),
                entry.data.get(CONF_ADDRESS) or entry.data.get(CONF_MAC),
            )
            if address is not None and address not in configured:
                devices[address] = f"Lock Ultra ({address[-5:]}) — {entry.title}"

        for info in bluetooth.async_discovered_service_info(
            self.hass, connectable=False
        ):
            address = info.address.upper()
            if address not in configured and is_lock_ultra(info.service_data):
                devices.setdefault(address, f"Lock Ultra ({address[-5:]})")
        return dict(sorted(devices.items()))

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Add one device from local metadata."""
        devices = self._cached_devices()
        errors = {}
        if user_input is not None:
            address = user_input[CONF_ADDRESS].upper()
            await self.async_set_unique_id(address)
            self._abort_if_unique_id_configured()
            if address in devices:
                return self.async_create_entry(
                    title=f"Lock Ultra ({address[-5:]})",
                    data={CONF_ADDRESS: address},
                )
            errors["base"] = "device_not_found"

        if not devices:
            return self.async_abort(reason="no_devices_found")

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): vol.In(devices)}),
            errors=errors,
        )
