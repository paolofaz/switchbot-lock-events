"""Subscribe to HA's existing Bluetooth stream without requesting radio work."""

from __future__ import annotations

import time
from collections.abc import Callable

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
        self._listeners: set[Callable[[], None]] = set()
        self._event_listeners: set[Callable[[str], None]] = set()
        self.delivered_events = 0

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Subscribe to local updates; never register a second BLE callback."""
        self._listeners.add(listener)

        @callback
        def remove() -> None:
            self._listeners.discard(listener)

        return remove

    @callback
    def async_add_event_listener(self, listener: Callable[[str], None]) -> Callable[[], None]:
        """Subscribe to new confirmed observations only; never replay."""
        self._event_listeners.add(listener)

        @callback
        def remove() -> None:
            self._event_listeners.discard(listener)

        return remove

    @callback
    def async_start(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Seed from existing cache, then subscribe passively with replay disabled."""
        cached = bluetooth.async_last_service_info(
            hass, entry.data[CONF_ADDRESS], connectable=False
        )
        if cached is not None:
            self.observer.seed_cache(cached.time, cached.manufacturer_data)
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
        event = self.observer.observe(service_info.time, service_info.manufacturer_data)
        if event is not None and self._event_listeners:
            for listener in tuple(self._event_listeners):
                listener(event)
            self.delivered_events += 1
        for listener in tuple(self._listeners):
            listener()
