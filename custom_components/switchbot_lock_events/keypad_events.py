"""Conservative keypad-only operation confirmation, independent of HA."""

from collections import Counter

from .parser import Observation

EVENT_TYPES = ("locked", "fingerprint_unlocked", "pin_unlocked")
# Only experimentally observed patterns; do not infer unknown methods.
RULES = {
    "80_xx_f0": ("locked", "locking", "locked", False),
    "83_xx_f0": ("fingerprint_unlocked", "unlocking", "unlocked", True),
    "81_xx_f0": ("pin_unlocked", "unlocking", "unlocked", True),
}
# Checked on reception only; never schedules a timer.
CONFIRM_WINDOW_SECONDS = 15


class KeypadEvents:
    """Track only a baseline and one pending keypad operation."""

    def __init__(self) -> None:
        self._previous: Observation | None = None
        self._pending: tuple[str, str, str, float] | None = None
        self.counts: Counter[str] = Counter()
        self.cancelled = 0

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
            return None  # Same observation from another proxy.
        if delta != 1:
            self.reset()
            self._previous = obs
            return None

        self._previous = obs
        if self._pending is not None:
            event, pattern, final, started = self._pending
            rule = RULES[pattern]
            if (
                obs.tail_pattern == pattern
                and obs.credential_byte_nonzero == rule[3]
                and 0 <= observed_at - started <= CONFIRM_WINDOW_SECONDS
            ):
                if obs.lock_state == final:
                    self._pending = None
                    self.counts[event] += 1
                    return event
                if obs.lock_state == rule[1]:
                    return None
            self.cancelled += 1
            self._pending = None
            # An interrupted operation is ambiguous; don't promote this frame.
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
        return None

    def diagnostics(self) -> dict:
        return {
            "confirmed_operations": {event: self.counts[event] for event in EVENT_TYPES},
            "pending_operation": self._pending[0] if self._pending else None,
            "cancelled_operations": self.cancelled,
        }
