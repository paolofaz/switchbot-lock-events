# SwitchBot Lock Events

<p align="center">
  <img src="custom_components/switchbot_lock_events/brand/icon@2x.png" alt="SwitchBot Lock Events icon" width="144">
</p>

[![GitHub release](https://img.shields.io/github/v/release/paolofaz/switchbot-lock-events)](https://github.com/paolofaz/switchbot-lock-events/releases/latest)
[![HACS](https://img.shields.io/badge/HACS-Custom%20repository-blue)](https://www.hacs.xyz/)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.11.1%2B-18BCF2)](https://www.home-assistant.io/)

**Bring SwitchBot Keypad access events into Home Assistant — locally, passively and without interfering with your existing lock integration.**

SwitchBot Lock Events is a custom Home Assistant integration for the SwitchBot Lock Ultra paired with Keypad Vision (E265). It adds information about **how the lock is operated from the keypad**, rather than simply reporting whether it is locked or unlocked.

Use the detected access method to build personalized automations, receive notifications, turn on entrance lights or record keypad activity in Home Assistant.

## Features

- Detects keypad locking and unlocking by PIN, fingerprint, NFC card and facial recognition.
- Reports unlock events as soon as the beginning of motor movement is observed, without waiting for the lock to finish unlocking.
- Reports a separate method-specific completion event when a matching unlock operation reaches the observed unlocked state.
- Reports keypad locking after the locked state is observed.
- Exposes a single native Home Assistant event entity per configured lock.
- Filters repeated observations and distinguishes full unlocking from latch-only movement on an already unlocked lock.
- Works with the existing Home Assistant Bluetooth infrastructure, including ESPHome Bluetooth proxies.
- Fully local and passive: no cloud account, polling, additional Bluetooth connections or active scan requests.
- Coexists with the native SwitchBot Bluetooth integration.
- Configuration through the Home Assistant UI, with English and Italian translations.

## Supported hardware

| Device | Support |
| --- | --- |
| SwitchBot Lock Ultra | Supported |
| SwitchBot Keypad Vision (E265), paired with Lock Ultra | Supported |
| Other SwitchBot locks and keypads | Not validated |

Requires Home Assistant **2026.11.1 or later**, as declared in the HACS configuration, and a working Home Assistant Bluetooth setup. Hardware validation has been performed with Lock Ultra and Keypad Vision on Home Assistant Container 2026.12.2. Other firmware and hardware combinations may behave differently.

## How it works

The integration listens to Bluetooth Low Energy (BLE) advertisements from the selected Lock Ultra through Home Assistant's shared Bluetooth infrastructure.

When the keypad operates the lock, the advertisements can carry information associated with the access method and motor state. SwitchBot Lock Events correlates consecutive observations to recognize a new keypad operation, filtering persistent metadata and repeated observations.

```mermaid
flowchart LR
    K[SwitchBot Keypad Vision] --> L[SwitchBot Lock Ultra]
    L -->|BLE advertisements| B[Home Assistant Bluetooth]
    B --> N[Native SwitchBot integration]
    B --> E[SwitchBot Lock Events]
    E --> A[Event entity and automations]
```

The native SwitchBot integration remains responsible for lock control and normal lock status. SwitchBot Lock Events adds access-method notifications; it does not replace the native integration or send commands to the lock.

## Available events

All nine event types are exposed by the same Home Assistant event entity.

| Event type | Description | When reported |
| --- | --- | --- |
| `locked` | Locking from the keypad | Observed lock completion |
| `pin_unlocking` | Unlocking using a PIN | Observed motor start |
| `fingerprint_unlocking` | Unlocking using a fingerprint | Observed motor start |
| `nfc_unlocking` | Unlocking using an NFC card | Observed motor start |
| `face_unlocking` | Unlocking using facial recognition | Observed motor start |
| `pin_unlocked` | PIN unlock completed | Observed unlocked state |
| `fingerprint_unlocked` | Fingerprint unlock completed | Observed unlocked state |
| `nfc_unlocked` | NFC unlock completed | Observed unlocked state |
| `face_unlocked` | Facial recognition unlock completed | Observed unlocked state |

### Why report unlock events early?

Unlike a conventional lock-state notification, the unlock event is reported at the beginning of the observed unlocking movement. This allows Home Assistant to react while the motor is still running, for example by turning on entrance lights before the door opens.

When the matching operation is observed reaching the unlocked state, a separate `*_unlocked` event records completion. The event entity then shows the completed operation instead of remaining on the in-progress event. A completion is never inferred merely from elapsed time; if observations are missing or ambiguous, the start event may remain the last event shown. The actual lead time depends on Bluetooth reception, lock behavior and Home Assistant processing.

Manual locking or unlocking, app-controlled operations and door movement alone are not intended to generate keypad events. Presenting an NFC card while the lock is already unlocked may retract the latch, but is not treated as a new full unlock. The integration does not implement an NFC toggle.

## Installation

### HACS / Marketplace

[![Open your Home Assistant instance and add this repository to HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=paolofaz&repository=switchbot-lock-events&category=integration)

Alternatively:

1. Open HACS in Home Assistant.
2. Open the menu and select **Custom repositories**.
3. Add `https://github.com/paolofaz/switchbot-lock-events`.
4. Select **Integration** as the category.
5. Find **SwitchBot Lock Events**, download it and restart Home Assistant.

### Configuration

1. Go to **Settings → Devices & services → Add integration**.
2. Search for **SwitchBot Lock Events**.
3. Select your Lock Ultra from the available devices.
4. Complete setup.

The integration discovers a Lock Ultra from the native SwitchBot Bluetooth configuration or Home Assistant's existing Bluetooth cache. If the device is not listed, verify that it is configured in the native integration and visible to Home Assistant Bluetooth.

No SwitchBot credentials, keypad PINs or additional pairing are required.

## Using events in automations

Find the event entity under the SwitchBot Lock Events device or in **Developer tools → States**. The entity state represents the time of the last reported event; its `event_type` attribute identifies the operation.

Use the native `event.received` trigger to select one or more event types. Unlike a trigger that watches only for changes to the `event_type` attribute, this is intended to handle repeated events of the same type.

### Example: turn on an entrance light for any keypad unlock

```yaml
alias: SwitchBot - Entrance light on keypad unlock
triggers:
  - trigger: event.received
    target:
      entity_id: event.switchbot_keypad_keypad_events
    options:
      event_type:
        - pin_unlocking
        - fingerprint_unlocking
        - nfc_unlocking
        - face_unlocking
actions:
  - action: light.turn_on
    target:
      entity_id: light.entrance
mode: single
```

Replace the example entity IDs with those in your installation. The generated event entity ID may depend on your Home Assistant language and device naming.

For a keypad-lock automation, select only the `locked` event type. Choose `*_unlocking` for early notifications or `*_unlocked` for observed completion. Existing `*_unlocking` triggers are unchanged. An automation listening to both phases may trigger twice per successful operation; select just the phase you need.

### Security considerations

BLE advertisements are not authenticated proof of identity or authorization. An unlock-start event also does not guarantee that the motor completes its operation successfully. Completion events are still unauthenticated observations, not proof of identity or authorization.

**Never use these events as the sole authorization to disarm an alarm or unlock a door.** Security-sensitive automations must require independent, trusted authorization. This integration is designed for observation and notifications, not access control.

## Privacy and Bluetooth coexistence

SwitchBot Lock Events uses Home Assistant's existing passive Bluetooth callback stream. It does not create its own scanner, request active scanning, connect to the lock, read or write GATT characteristics, poll the device or modify pairing information.

No external services or additional Python dependencies are required. The native integration's configuration is used only to identify the model and Bluetooth address. The integration does not retrieve PINs, fingerprint data, face templates or NFC credential identifiers.

Home Assistant may retain the event entity's timestamps and access-method history through Recorder, according to your Recorder configuration.

## Diagnostics and troubleshooting

If events are missing or unexpected:

1. Check that the selected lock is visible to Home Assistant Bluetooth and that the native SwitchBot integration is working.
2. Verify that nearby Bluetooth adapters or ESPHome proxies provide adequate reception.
3. Confirm that the event entity is enabled and that your automation uses the correct entity ID and event type.
4. Download diagnostics from the integration menu in **Settings → Devices & services**.

Diagnostics include bounded observation history, callback counts, operation counters and observed motor movement intervals. The integration's diagnostic payload does not export raw advertisements, exact credential values, source addresses or absolute access timestamps. Review Home Assistant's surrounding diagnostic metadata before sharing it.

Bluetooth reception is best-effort. Missing or ambiguous observations can cause events to be skipped. At startup, a recent suitable Bluetooth cache observation may establish the initial context; when none is available, the first operation may be missed. Events are never reconstructed after downtime, and restoration of the previous entity state is not a new keypad operation.

## Support and contributions

Report reproducible issues or suggest improvements in [GitHub Issues](https://github.com/paolofaz/switchbot-lock-events/issues). Include your lock and keypad models, firmware versions, Home Assistant version, the operation performed and relevant sanitized diagnostics.

For implementation details, see [RESEARCH.md](RESEARCH.md).
