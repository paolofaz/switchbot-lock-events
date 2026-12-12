"""Constants for the passive diagnostic integration."""

DOMAIN = "switchbot_lock_events"
MANUFACTURER_ID = 0x0969
SERVICE_UUIDS = (
    "0000fd3d-0000-1000-8000-00805f9b34fb",
    "00000d00-0000-1000-8000-00805f9b34fb",
)
LOCK_ULTRA_MARKERS = (bytes.fromhex("0010a5b8"), bytes.fromhex("0110a5b8"))
OBSERVED_PAYLOAD_LENGTH = 15
