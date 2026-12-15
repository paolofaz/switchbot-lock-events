# SwitchBot Lock Events

**Experimental 0.x releases — for controlled testing, not stable.**

A passive companion to Home Assistant's native SwitchBot Bluetooth integration. Initial target: SwitchBot Lock Ultra with Keypad Vision E265. This stage counts HA advertisement callbacks and aggregates known state fields and experimental trailing-byte patterns. Adds a bounded sanitized ordered diagnostic trace and experimental pattern-run counts. One experimental keypad EventEntity and no control entities. An optional disabled-by-default diagnostic sensor displays compact live counters.

No extra scanner, active scan request, Bluetooth connection, GATT, polling, cloud calls, pairing changes or shared cache mutation. Uses HA Bluetooth callbacks (PASSIVE, connectable=False, replay disabled); config flow reads existing native device metadata and the Bluetooth cache. Other integrations retain their existing scanning and connection behavior.

## Version 0.5.0

Target API inspected: HA Core 2026.11.1. No older-version support claimed. Install through Home Assistant Settings > Marketplace: add `https://github.com/paolofaz/switchbot-lock-events` as a custom repository, category Integration, then install release v0.5.0 and restart Home Assistant if requested. Use Marketplace updates for subsequent versions. Follow TESTING.md. Do not replace the native SwitchBot integration.

Add the integration through Settings > Devices & services > Add integration > SwitchBot Lock Events. Select a Lock Ultra already configured in the native SwitchBot Bluetooth integration or recognized in the existing cache. The native configuration is read only for its model and Bluetooth address; no credentials are read or copied. If not listed, check the native integration. No active scanning or manual address fallback.

Download integration diagnostics before and after a normal authorized lock/unlock. It contains aggregate callback/parser counts and up to 50 sanitized observations in order; no raw payload, address, PIN, credential ID or event timestamps. A count is not an access event or a count of all RF advertisements. Counters and trace reset on reload/restart. The trace contains lock/door bits and method categories but no actual credential values, source addresses or timestamps. Pattern-run starts are hypotheses, not confirmed successful operations. The product output is a single keypad EventEntity. Only experimentally recognized keypad lock and fingerprint, PIN, NFC and face unlock-start operations generate events. Remove/disable only this custom integration to roll back.

Never use unauthenticated BLE data as sole authorization to disarm an alarm or unlock a door.

All 0.x versions are experimental test builds. Version 1.0.0 will be the first stable release after real-installation acceptance. GitHub releases are created only after offline checks pass; those checks do not prove compatibility on a real installation.

See [RESEARCH](RESEARCH.md), [ROADMAP](ROADMAP.md) and [TESTING](TESTING.md).

## Optional debug sensor

Enable the disabled diagnostic entity under Settings > Devices & services > SwitchBot Lock Events > entities. The sensor state is the callback count since setup. Attributes include the last candidate, pattern, sequence delta, reason and candidate counts. Candidates are experimental, not confirmed actions. The full 50-row trace stays in downloaded diagnostics, not sensor attributes. No polling or second BLE subscription. Disabling the sensor does not disable observation. If enabled, HA Recorder can persist sensor states/attributes; optionally exclude this entity from Recorder to keep live testing data out of history. Counters reset on integration reload or HA restart.

## Experimental keypad event entity

One event entity per configured lock, with event_type `locked`, `fingerprint_unlocking`, `pin_unlocking`, `nfc_unlocking` or `face_unlocking`. Unlock notifications are emitted on the observed beginning of motor motion, not on completion. Lock remains reported only after observed completion. This is a breaking change from the experimental 0.4.0 unlock type names; HA can restore an old event type until the next event. No second unlock notification is emitted at completion. Existing conservative baseline, consecutive sequence and pattern checks remain. Completion is tracked separately in diagnostics, including aggregate observed motion durations in milliseconds (not exact access times). The 15-second confirmation window is provisional and checked only on callbacks. An early notification can be followed by failed motion or missing confirmation. At startup, a stable known observation from HA's existing cache (maximum age 30 seconds) may seed the event baseline without replay. No extra radio work is requested. If unavailable, stale or unsuitable, the first operation can still be missed. The optional diagnostic trace exposes the experimental method byte for F0 patterns, never the credential byte itself. Unknown codes do not generate events. These unauthenticated observations must never be used as sole authorization to disarm an alarm or unlock a door. NFC and face recognition are experimental mappings from controlled Lock Ultra / Keypad Vision trials. An unlock notification requires a prior locked observation; latch-only motion when already unlocked does not emit an unlock notification. There is no NFC toggle or automatic lock command.
