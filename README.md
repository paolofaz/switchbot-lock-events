# SwitchBot Lock Events

**Experimental 0.x releases — for controlled testing, not stable.**

A passive companion to Home Assistant's native SwitchBot Bluetooth integration. Initial target: SwitchBot Lock Ultra with Keypad Vision E265. This stage counts HA advertisement callbacks and aggregates known state fields and experimental trailing-byte patterns. Adds a bounded sanitized ordered diagnostic trace and experimental pattern-run counts. No access events or entities.

No extra scanner, active scan request, Bluetooth connection, GATT, polling, cloud calls, pairing changes or shared cache mutation. Uses HA Bluetooth callbacks (PASSIVE, connectable=False, replay disabled); config flow reads existing native device metadata and the Bluetooth cache. Other integrations retain their existing scanning and connection behavior.

## Version 0.3.0

Target API inspected: HA Core 2026.11.1. No older-version support claimed. Install through Home Assistant Settings > Marketplace: add `https://github.com/paolofaz/switchbot-lock-events` as a custom repository, category Integration, then install release v0.3.0 and restart Home Assistant if requested. Use Marketplace updates for subsequent versions. Follow TESTING.md. Do not replace the native SwitchBot integration.

Add the integration through Settings > Devices & services > Add integration > SwitchBot Lock Events. Select a Lock Ultra already configured in the native SwitchBot Bluetooth integration or recognized in the existing cache. The native configuration is read only for its model and Bluetooth address; no credentials are read or copied. If not listed, check the native integration. No active scanning or manual address fallback.

Download integration diagnostics before and after a normal authorized lock/unlock. It contains aggregate callback/parser counts and up to 50 sanitized observations in order; no raw payload, address, PIN, credential ID or event timestamps. A count is not an access event or a count of all RF advertisements. Counters and trace reset on reload/restart. The trace contains lock/door bits and method categories but no actual credential values, source addresses or timestamps. Pattern-run starts are hypotheses, not confirmed successful operations. The planned product output is a single keypad EventEntity. No automatic event or entity in this stage. Remove/disable only this custom integration to roll back.

Never use unauthenticated BLE data as sole authorization to disarm an alarm or unlock a door.

All 0.x versions are experimental test builds. Version 1.0.0 will be the first stable release after real-installation acceptance. GitHub releases are created only after offline checks pass; those checks do not prove compatibility on a real installation.

See [RESEARCH](RESEARCH.md), [ROADMAP](ROADMAP.md) and [TESTING](TESTING.md).
