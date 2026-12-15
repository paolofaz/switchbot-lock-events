# SwitchBot Lock Events

A passive companion to Home Assistant's native SwitchBot Bluetooth integration, tested with Lock Ultra and Keypad Vision E265 on Home Assistant Container 2026.12.2.

Version 1.0.0 is the first stable feature release for this tested configuration, not a guarantee of complete BLE reception or security-grade access detection. Other models and firmware combinations have not been validated.

## Features

One Home Assistant event entity per configured lock; no additional lock, door or diagnostic sensor and no control services.

| Event type | Meaning |
| --- | --- |
| `locked` | Keypad lock, observed completion |
| `fingerprint_unlocking` | Fingerprint unlock, observed motor start |
| `pin_unlocking` | PIN unlock, observed motor start |
| `nfc_unlocking` | NFC unlock, observed motor start |
| `face_unlocking` | Face unlock, observed motor start |

No second notification at unlock completion. Manual and app-controlled actions are not intended to generate keypad events. Motion on an already unlocked lock, including repeated NFC latch operation, is excluded. No NFC toggle or automatic lock command.

**Never use unauthenticated BLE observations as sole authorization to disarm an alarm or unlock a door.** An early notification does not prove successful unlocking, identity or authorization.

## Installation

In Home Assistant Marketplace/HACS add `https://github.com/paolofaz/switchbot-lock-events` as a custom repository, category Integration. Install v1.0.0, restart HA and add SwitchBot Lock Events in Settings > Devices & services. Select a Lock Ultra already configured in native SwitchBot Bluetooth or recognized in the existing Bluetooth cache. Keep the native integration installed.

Existing users can update without re-adding the integration. The event entity retains its unique ID; the obsolete debug sensor is removed from the entity registry for the corresponding config entry. Existing historical Recorder data is not purged by this integration.

## Passive operation and limitations

Uses HA Bluetooth callbacks (PASSIVE, connectable=False, replay disabled). No additional scanner, active scan request, BLE connection, GATT, polling, cloud calls, pairing change or cache mutation. Uses native configuration only for model and address, never credentials.

At setup a known stable cached observation no older than 30 seconds can seed context without replay. If unavailable, the first real event may be missed. Gaps, ambiguous sequences and missing callbacks can also suppress events. Events are never reconstructed after downtime. The HA event entity may restore its previous state; that is not a new operation. Unlock start and completion are distinct; a motor-start notification can be followed by failed motion or missing confirmation.

## Diagnostics

Download diagnostics from the integration menu. The in-memory bounded trace (50 observations), aggregate counters and observed motion intervals remain available without a diagnostic sensor. No raw frames, exact credential values, source addresses or absolute access timestamps are exported by the integration's diagnostic payload. HA's surrounding diagnostic metadata may include other installation information; review before sharing. Counters reset on reload/restart.

The 0.5.0 controlled acceptance run delivered seven expected notifications across all five event types, with no extra notification for repeat NFC latch motion. A sequence discontinuity was observed outside the confirmed motor transition pairs. Long-term reliability, other hardware and all restart/reception conditions remain unverified. GitHub releases require passing offline tests; the 1.0.0 entity cleanup still requires an on-device upgrade smoke test.

See [RESEARCH](RESEARCH.md), [ROADMAP](ROADMAP.md) and [TESTING](TESTING.md).
