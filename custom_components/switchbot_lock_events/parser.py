"""Diagnostic decoder for the observed 15-byte Lock Ultra layout."""

from dataclasses import dataclass

from .const import OBSERVED_PAYLOAD_LENGTH

LOCK_STATES = (
    "locked", "unlocked", "locking", "unlocking", "locking_stopped",
    "unlocking_stopped", "not_fully_locked", "half_locked",
)
TAIL_PATTERNS = {0x80: "80_xx_f0", 0x81: "81_xx_f0", 0x83: "83_xx_f0", 0x82: "82_xx_f0", 0x86: "86_xx_f0"}


@dataclass(frozen=True)
class Observation:
    sequence: int
    lock_state: str
    door_open: bool
    tail_pattern: str
    credential_byte_nonzero: bool
    final_byte_pattern: str
    method_code: str | None = None


def parse(payload: bytes) -> Observation | None:
    """Parse known fields, never return the actual credential byte."""
    if len(payload) != OBSERVED_PAYLOAD_LENGTH:
        return None
    status = (payload[7] & 0x78) >> 3
    if payload[12:] == bytes(3):
        tail = "00_00_00"
    elif payload[14] == 0xF0:
        tail = TAIL_PATTERNS.get(payload[12], "other")
    else:
        tail = "other"
    return Observation(
        sequence=payload[6],
        lock_state=LOCK_STATES[status] if status < len(LOCK_STATES) else "unknown",
        door_open=bool(payload[8] & 0x10),
        tail_pattern=tail,
        credential_byte_nonzero=bool(payload[13]),
        final_byte_pattern={0: "00", 0xF0: "f0"}.get(payload[14], "other"),
        # Diagnostic method byte only; never export the credential byte at offset 13.
        method_code=f"{payload[12]:02x}" if payload[14] == 0xF0 else None,
    )
