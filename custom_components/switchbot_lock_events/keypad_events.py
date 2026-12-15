"""Keypad motor-start and observed completion notifications."""

from collections import Counter

from .parser import Observation

START_EVENT_TYPES = ("locked", "fingerprint_unlocking", "pin_unlocking", "nfc_unlocking", "face_unlocking")
COMPLETION_EVENT_TYPES = ("fingerprint_unlocked", "pin_unlocked", "nfc_unlocked", "face_unlocked")
EVENT_TYPES = START_EVENT_TYPES + COMPLETION_EVENT_TYPES
# Only experimentally observed patterns. Neither motion nor completion is authorization.
RULES = {
    "80_xx_f0": ("locked", "locking", "locked", False),
    "83_xx_f0": ("fingerprint_unlocking", "unlocking", "unlocked", True),
    "81_xx_f0": ("pin_unlocking", "unlocking", "unlocked", True),
    "82_xx_f0": ("nfc_unlocking", "unlocking", "unlocked", True),
    "86_xx_f0": ("face_unlocking", "unlocking", "unlocked", False),
}
CONFIRM_WINDOW_SECONDS = 15


class KeypadEvents:
    """Track a baseline and one pending operation; no timers or replay."""

    def __init__(self) -> None:
        self._previous: Observation | None = None
        self._pending: tuple[str, str, str, float] | None = None
        self.counts: Counter[str] = Counter()
        self.started: Counter[str] = Counter()
        self.cancelled = 0
        self._duration_count = 0
        self._duration_min: int | None = None
        self._duration_max: int | None = None
        self._duration_last: int | None = None

    def seed_baseline(self, obs: Observation) -> bool:
        """A stable known observation may seed context, never a pending event."""
        if (
            self._previous is not None
            or self._pending is not None
            or obs.lock_state not in {"locked", "unlocked", "not_fully_locked", "half_locked"}
            or (obs.tail_pattern not in RULES and obs.tail_pattern != "00_00_00")
        ):
            return False
        self._previous = obs
        return True

    def reset(self) -> None:
        if self._pending is not None:
            self.cancelled += 1
        self._pending = None
        self._previous = None

    def observe(self, obs: Observation, observed_at: float) -> str | None:
        previous = self._previous
        if obs.tail_pattern not in RULES and obs.tail_pattern != "00_00_00":
            self.reset()
            return None
        if previous is None:
            self._previous = obs
            return None
        delta = (obs.sequence - previous.sequence) % 256
        if delta == 0 and obs == previous:
            return None
        if delta != 1:
            self.reset()
            self._previous = obs
            return None

        self._previous = obs
        if self._pending is not None:
            event, pattern, final, started = self._pending
            rule = RULES[pattern]
            elapsed = observed_at - started
            if (
                obs.tail_pattern == pattern
                and obs.credential_byte_nonzero == rule[3]
                and 0 <= elapsed <= CONFIRM_WINDOW_SECONDS
            ):
                if obs.lock_state == final:
                    self._pending = None
                    completion = event.replace("_unlocking", "_unlocked")
                    self.counts[completion] += 1
                    if final == "unlocked":
                        duration = round(elapsed * 1000)
                        self._duration_count += 1
                        self._duration_last = duration
                        self._duration_min = duration if self._duration_min is None else min(duration, self._duration_min)
                        self._duration_max = duration if self._duration_max is None else max(duration, self._duration_max)
                    # Report only an observed completion of the matching pending operation.
                    return completion
                if obs.lock_state == rule[1]:
                    return None
            self.cancelled += 1
            self._pending = None
            return None

        rule = RULES.get(obs.tail_pattern)
        if rule is None or obs.tail_pattern == previous.tail_pattern:
            return None
        event, motion, final, credential_nonzero = rule
        previous_states = (
            {"unlocked", "not_fully_locked", "half_locked"}
            if event == "locked" else {"locked"}
        )
        if (
            previous.lock_state in previous_states
            and obs.lock_state == motion
            and obs.credential_byte_nonzero == credential_nonzero
        ):
            self._pending = (event, obs.tail_pattern, final, observed_at)
            self.started[event] += 1
            # This is an unauthenticated observation of motor motion, not authorization.
            return event if motion == "unlocking" else None
        return None

    def diagnostics(self) -> dict:
        return {
            "started_operations": {event: self.started[event] for event in START_EVENT_TYPES},
            "confirmed_operations": {
                event: self.counts[event]
                for event in ("locked",) + COMPLETION_EVENT_TYPES
            },
            "pending_operation": self._pending[0] if self._pending else None,
            "cancelled_operations": self.cancelled,
            "unlock_motion_duration_ms": {
                "samples": self._duration_count,
                "last": self._duration_last,
                "min": self._duration_min,
                "max": self._duration_max,
            },
        }
