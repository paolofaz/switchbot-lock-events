"""Pure, bounded diagnostic helpers; no Bluetooth or HA dependencies."""

from dataclasses import dataclass
from typing import Mapping

from .const import LOCK_ULTRA_MARKERS, MANUFACTURER_ID, OBSERVED_PAYLOAD_LENGTH, SERVICE_UUIDS


def is_lock_ultra(service_data: Mapping[str, bytes]) -> bool:
    """Recognize the upstream Lock Ultra service-data suffix.

    Match the service UUID order and suffix positions used by upstream.
    Absence of the marker is not evidence that a device is unsupported.
    """
    for uuid in SERVICE_UUIDS:
        if uuid in service_data:
            data = service_data[uuid]
            return len(data) > 5 and (
                data[-4:] in LOCK_ULTRA_MARKERS
                or data[-5:-1] in LOCK_ULTRA_MARKERS
            )
    return False


@dataclass
class Observer:
    """Count callbacks, not access events or all on-air packets."""

    started: float
    received: int = 0
    stale: int = 0
    missing_manufacturer_data: int = 0
    unexpected_length: int = 0
    expected_length: int = 0

    def observe(self, observed_at: float, manufacturer_data: Mapping[int, bytes]) -> None:
        """Aggregate only; do not retain raw frames or credential values."""
        self.received += 1
        if observed_at <= self.started:
            self.stale += 1
            return
        payload = manufacturer_data.get(MANUFACTURER_ID)
        if payload is None:
            self.missing_manufacturer_data += 1
        elif len(payload) != OBSERVED_PAYLOAD_LENGTH:
            self.unexpected_length += 1
        else:
            self.expected_length += 1

    def diagnostics(self) -> dict[str, int | bool]:
        """Export only non-identifying aggregate counts."""
        return {
            "received_callbacks": self.received,
            "ignored_pre_start_callbacks": self.stale,
            "missing_manufacturer_data": self.missing_manufacturer_data,
            "unexpected_payload_length": self.unexpected_length,
            "expected_payload_length": self.expected_length,
            "live_expected_length_observed": self.expected_length > 0,
        }
