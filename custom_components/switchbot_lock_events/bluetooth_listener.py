"""Subscribe to HA's existing Bluetooth stream without requesting radio work."""

from __future__ import annotations

import time

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth.match import BluetoothCallbackMatcher
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant, callback

from .observer import Observer


class PassiveListener:
    """One local, diagnostic-only subscription per configured address."""

    def __init__(self) -> None:
        self.observer = Observer(started=time.monotonic())

    @callback
    def async_start(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Register a passive subscription and cancel it on entry unload."""
        entry.async_on_unload(
            bluetooth.async_register_callback(
                hass,
                self._async_advertisement,
                BluetoothCallbackMatcher(
                    address=entry.data[CONF_ADDRESS],
                    connectable=False,
                ),
                bluetooth.BluetoothScanningMode.PASSIVE,
                replay=bluetooth.BluetoothCallbackReplay.DISABLED,
            )
        )

    @callback
    def _async_advertisement(
        self,
        service_info: bluetooth.BluetoothServiceInfoBleak,
        change: bluetooth.BluetoothChange,
    ) -> None:
        """Inspect the received metadata only; never send or request data."""
        self.observer.observe(service_info.time, service_info.manufacturer_data)
