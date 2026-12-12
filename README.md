# SwitchBot Lock Events

**Experimental development only — not released.**

A passive companion to Home Assistant's native SwitchBot Bluetooth integration. Initial target: SwitchBot Lock Ultra with Keypad Vision E265. This stage only counts HA advertisement callbacks; it does not interpret access events or create entities.

No extra scanner, active scan request, Bluetooth connection, GATT, polling, cloud calls, pairing changes or shared cache mutation. Uses HA Bluetooth callbacks (PASSIVE, connectable=False, replay disabled); config flow reads only the existing cache. Other integrations retain their existing scanning and connection behavior.

## Development stage 0.1.0-dev.1

Target API inspected: HA Core 2026.11.1. No older-version support claimed. No HACS release; install a pinned development revision manually for controlled testing only, following TESTING.md. Do not copy any files into the native switchbot component.

Add the integration through Settings > Devices & services > Add integration > SwitchBot Lock Events. Select a Lock Ultra observed in the cache. If not listed, use the lock normally and retry; do not trigger active scanning. This first iteration deliberately requires a known model marker; no manual fallback yet.

Download integration diagnostics before and after a normal authorized lock/unlock. It contains only aggregate callback counts; no raw payload, address, PIN, credential ID or event timestamps. A count is not an access event or a count of all RF advertisements. Counters reset on reload/restart. No automatic event or entity in this stage. Remove/disable only this custom integration to roll back.

Never use unauthenticated BLE data as sole authorization to disarm an alarm or unlock a door.

See [RESEARCH](RESEARCH.md), [ROADMAP](ROADMAP.md) and [TESTING](TESTING.md).
