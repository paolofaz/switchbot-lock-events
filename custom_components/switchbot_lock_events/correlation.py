"""Experimental keypad pattern-run diagnostics, not access events."""

from collections import Counter, deque

from .parser import Observation

TRACE_LIMIT = 50
PATTERNS = {
    "80_xx_f0": "locked",
    "81_xx_f0": "pin_unlocked",
    "83_xx_f0": "fingerprint_unlocked",
}
KNOWN = frozenset(PATTERNS) | {"00_00_00"}


class KeypadTrace:
    """Compare adjacent observations without asserting successful operations."""

    def __init__(self) -> None:
        self._previous: Observation | None = None
        self._rows: deque[dict] = deque(maxlen=TRACE_LIMIT)
        self._index = 0
        self._starts: Counter[str] = Counter()
        self._repeated_patterns = 0
        self._baselines = 0

    def reset_baseline(self) -> None:
        """Do not bridge an invalid or ambiguous reception boundary."""
        self._previous = None

    def observe(self, observation: Observation) -> None:
        """Record sanitized ordering and experimental pattern-run boundaries."""
        previous = self._previous
        pattern = observation.tail_pattern
        candidate = None
        delta = None if previous is None else (
            observation.sequence - previous.sequence
        ) % 256
        if previous is None:
            reason = "baseline"
            self._baselines += 1
        elif pattern not in KNOWN or previous.tail_pattern not in KNOWN:
            reason = "unknown_pattern"
        elif pattern == previous.tail_pattern:
            reason = "same_pattern"
            if pattern in PATTERNS:
                self._repeated_patterns += 1
        elif delta == 0:
            reason = "ambiguous_same_sequence"
        elif pattern in PATTERNS:
            reason = "experimental_pattern_start"
            candidate = PATTERNS[pattern]
            self._starts[candidate] += 1
        else:
            reason = "non_keypad_pattern"

        self._index += 1
        self._rows.append({
            "observation": self._index,
            "sequence_delta": delta,
            "lock_state": observation.lock_state,
            "door_open": observation.door_open,
            "tail_pattern": pattern,
            "credential_byte_nonzero": observation.credential_byte_nonzero,
            "reason": reason,
            "candidate": candidate,
        })
        # No raw frames, credential values, addresses or timestamps retained.
        self._previous = observation if pattern in KNOWN else None

    def diagnostics(self) -> dict:
        return {
            "experimental_only": True,
            "pattern_run_starts": dict(self._starts),
            "repeated_keypad_patterns": self._repeated_patterns,
            "baselines": self._baselines,
            "trace_limit": TRACE_LIMIT,
            "trace": [dict(row) for row in self._rows],
        }
