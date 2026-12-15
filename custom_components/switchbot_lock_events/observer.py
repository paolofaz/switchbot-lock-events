"""Pure, bounded diagnostic helpers; no Bluetooth or HA dependencies."""

from dataclasses import dataclass, field
from typing import Mapping

from .const import LOCK_ULTRA_MARKERS, MANUFACTURER_ID, OBSERVED_PAYLOAD_LENGTH, SERVICE_UUIDS
from .parser import parse
from .correlation import KeypadTrace
from .keypad_events import KeypadEvents

CACHE_BASELINE_MAX_AGE_SECONDS = 30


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

    lock_states: dict[str, int] = field(default_factory=dict)
    door_states: dict[str, int] = field(default_factory=dict)
    tail_patterns: dict[str, int] = field(default_factory=dict)
    final_byte_patterns: dict[str, int] = field(default_factory=dict)
    credential_byte_nonzero: int = 0
    sequence_changes: int = 0
    sequence_repeats: int = 0
    out_of_order: int = 0
    _last_sequence: int | None = None
    _last_seen: float | None = None
    _keypad: KeypadTrace = field(default_factory=KeypadTrace)
    _events: KeypadEvents = field(default_factory=KeypadEvents)
    cache_baseline_seeded: bool = False

    def seed_cache(self, observed_at: float, manufacturer_data: Mapping[int, bytes]) -> bool:
        """Use only a recent pre-start stable observation, without replay or counts."""
        if self.received or self.cache_baseline_seeded:
            return False
        if not 0 <= self.started - observed_at <= CACHE_BASELINE_MAX_AGE_SECONDS:
            return False
        payload = manufacturer_data.get(MANUFACTURER_ID)
        if payload is None:
            return False
        obs = parse(payload)
        if obs is None or not self._events.seed_baseline(obs):
            return False
        self.cache_baseline_seeded = True
        return True

    def observe(self, observed_at: float, manufacturer_data: Mapping[int, bytes]) -> str | None:
        """Aggregate only; do not retain raw frames or credential values."""
        self.received += 1
        if observed_at <= self.started:
            self.stale += 1
            self._events.reset()
            return None
        payload = manufacturer_data.get(MANUFACTURER_ID)
        if payload is None:
            self.missing_manufacturer_data += 1
            self._keypad.reset_baseline()
            self._events.reset()
        elif len(payload) != OBSERVED_PAYLOAD_LENGTH:
            self.unexpected_length += 1
            self._keypad.reset_baseline()
            self._events.reset()
        else:
            self.expected_length += 1
            observation = parse(payload)
            if observation is None:
                return
            if self._last_seen is not None and observed_at < self._last_seen:
                self.out_of_order += 1
                self._keypad.reset_baseline()
                self._events.reset()
                return None
            self._last_seen = observed_at
            if self._last_sequence is not None:
                if observation.sequence == self._last_sequence:
                    self.sequence_repeats += 1
                else:
                    self.sequence_changes += 1
            self._last_sequence = observation.sequence
            for counts, key in (
                (self.lock_states, observation.lock_state),
                (self.door_states, "open" if observation.door_open else "closed"),
                (self.tail_patterns, observation.tail_pattern),
                (self.final_byte_patterns, observation.final_byte_pattern),
            ):
                counts[key] = counts.get(key, 0) + 1
            self.credential_byte_nonzero += int(observation.credential_byte_nonzero)
            self._keypad.observe(observation)
            return self._events.observe(observation, observed_at)
        return None

    def debug_summary(self) -> dict[str, object]:
        """Return a compact, non-identifying snapshot for the optional sensor."""
        return {
            "experimental_only": True,
            "cache_baseline_seeded": self.cache_baseline_seeded,
            "valid_length_callbacks": self.expected_length,
            "ignored_callbacks": (
                self.stale + self.missing_manufacturer_data
                + self.unexpected_length + self.out_of_order
            ),
            "sequence_changes": self.sequence_changes,
            "sequence_repeats": self.sequence_repeats,
            **self._keypad.debug_summary(),
            **self._events.diagnostics(),
        }

    def diagnostics(self) -> dict[str, object]:
        """Export only non-identifying aggregate counts."""
        return {
            "received_callbacks": self.received,
            "ignored_pre_start_callbacks": self.stale,
            "missing_manufacturer_data": self.missing_manufacturer_data,
            "unexpected_payload_length": self.unexpected_length,
            "expected_payload_length": self.expected_length,
            "live_expected_length_observed": self.expected_length > 0,
            "cache_baseline_seeded": self.cache_baseline_seeded,
            "keypad_diagnostics": self._keypad.diagnostics(),
            "keypad_events": self._events.diagnostics(),
            "parser": {
                "lock_state_observations": dict(self.lock_states),
                "door_state_observations": dict(self.door_states),
                "tail_pattern_observations": dict(self.tail_patterns),
                "final_byte_observations": dict(self.final_byte_patterns),
                "nonzero_credential_byte_observations": self.credential_byte_nonzero,
                "sequence_changes": self.sequence_changes,
                "sequence_repeats": self.sequence_repeats,
                "ignored_out_of_order_observations": self.out_of_order,
            },
        }


def native_lock_ultra_address(sensor_type: str | None, address: str | None) -> str | None:
    """Accept only the native integration's exact Lock Ultra model identifier."""
    if sensor_type != "lock_ultra" or not isinstance(address, str):
        return None
    address = address.strip().upper()
    # HA Bluetooth addresses are MAC addresses or platform-specific UUIDs.
    from re import fullmatch
    from uuid import UUID

    if fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", address):
        return address
    if fullmatch(r"[0-9A-F]{12}", address):
        return ":".join(address[i:i + 2] for i in range(0, 12, 2))
    try:
        if len(address) == 36:
            return str(UUID(address)).upper()
    except ValueError:
        pass
    return None
