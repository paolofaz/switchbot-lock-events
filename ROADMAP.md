# Development roadmap

Status: stable feature release 1.0.0 and branding update 1.1.0 published. 1.2.0 adds keypad unlock completion events; real-installation acceptance pending.

## Non-negotiable constraints

Passive consumption of Home Assistant's Bluetooth stream only. No extra BLE connection, scanner, active scan request, GATT, polling, pairing change, native integration modification, cloud account or control services. Existing ESPHome proxies and native SwitchBot remain unchanged. No use of unauthenticated observations as sole authorization to disarm an alarm. Each experimental release requires passing offline checks before publication and real-installation acceptance before advancing to new functionality.

## Stages

| Stage | Scope | Exit gate |
| --- | --- | --- |
| 0 — research | RESEARCH, ROADMAP, TESTING, architecture | Reconcile source gaps and agree on diagnostic scope |
| 0.1.0 | Config flow and passive address-filtered listener; memory-only aggregate diagnostics; unload | Receives existing advertisements, no extra radio operations, no native regression |
| 0.x — parser | Pure parser for known layout; safe unknown/short-packet handling; diagnostic observations only | Synthetic tests and real observations agree |
| 0.3.0 — keypad correlation | Bounded ordered diagnostic observations; derive minimal keypad-only event gating | Isolated keypad trials, repeated same method, restart/reload and non-keypad negative controls |
| 0.4.0 — keypad events | One HA EventEntity per lock; only experimentally validated keypad action types | No duplicates or stale events in acceptance trials; no manual/Bluetooth/door-only events |
| 1.0.0 | First stable release | All applicable TESTING gates pass; owner agrees to stable designation |
| 1.2.0 | Separate method-specific keypad unlock completion events; unchanged start types | One start and one matching observed completion; no standalone or duplicate completion; hardware acceptance |
| Later | Optional credential pseudonyms and additional models only after validation | Separate evidence and acceptance per feature |

No release date assumed. A failure stops progression; remove/disable the custom integration and retest native baseline. Prefer conservative missed candidates over false access claims. No event reconstruction after downtime.

## Architecture decision

Use HA's [public Bluetooth API](https://developers.home-assistant.io/docs/core/bluetooth/api/), not PySwitchbot internals or direct Bleak access.

1. User-initiated config flow selects an exact Lock Ultra from native SwitchBot Bluetooth config-entry metadata (model and address only) or HA's existing cache (async_discovered_service_info with connectable=False). No manual address fallback yet. Verify model with available evidence; otherwise reject/mark unsupported rather than guess. Never trigger an active scan. One entry per normalized address; no credentials or keypad pairing data.
2. Register async_register_callback for the selected address, with connectable=False and BluetoothScanningMode.PASSIVE. Confirm exact API signature against the target HA version. This consumes the shared stream from local adapters and ESPHome proxies without requesting an active scan or connections. Other integrations may independently use active scanning.
3. Validate manufacturer ID, model evidence and length before a pure parser sees the payload. Unknown/short layouts are ignored or counted, never coerced. Address filtering alone is not model validation. If model metadata is absent in a later frame, use only a previously validated session context; never assume any other device is compatible.
4. Per-config-entry in-memory observer; cheap synchronous callbacks, bounded state, no blocking work, no periodic polling. Use HA timestamps/monotonic age after verifying semantics. Optional async_track_unavailable with connectable=False; cancel registrations on unload using entry.async_on_unload.
5. Diagnostic export via diagnostics.py: aggregate counts of received callbacks, valid/unsupported layouts, duplicate observations and baseline status; redact address, raw payload, credential IDs, names, source identifiers and detailed access times. No log spam. No automatic history of credentials, event bus emission or control entity in 0.1.0.

### Minimal keypad event correlation (not a lock state machine)

The sole product output is a keypad operation notification. Do not expose a parallel lock, door or last-state sensor. Retain only the minimal bounded internal context needed to distinguish a new keypad operation from persistent metadata: baseline at startup, prior observations, and conservative re-arming evidence. A timeout alone, a sequence change alone, or a method change alone cannot establish a fresh operation. Do not implement a general lock/door state machine; use native state bits only as internal correlation evidence if tests show they help. Discard out-of-order/ambiguous observations, resynchronize on gaps/reload, and never reconstruct missing events. Prefer missed observations over false attribution.

Use Home Assistant's [EventEntity](https://contributors.home-assistant.io/core/entities/event/) (one per configured lock; illustrative entity ID event.switchbot_keypad). Event types: locked (keypad only), fingerprint_unlocking, pin_unlocking, nfc_unlocking, face_unlocking, plus the corresponding fingerprint_unlocked, pin_unlocked, nfc_unlocked and face_unlocked completions in 1.2.0. Enable each only after its correlation has been experimentally validated; no guesses for unknown methods. No parallel event bus API or sensor required. The timestamp of a real newly detected event allows consecutive events of the same type; startup or reload must never manufacture an event. No credential identifier in entity attributes by default. HA Recorder may keep event type/time history once an event entity exists; diagnostics should remain sanitized. These are unauthenticated observations, never authorization.

## Proposed repository layout

```text
LICENSE
README.md
RESEARCH.md
ROADMAP.md
TESTING.md
hacs.json
custom_components/switchbot_lock_events/
    __init__.py
    manifest.json
    const.py
    config_flow.py
    bluetooth_listener.py
    parser.py
    observer.py
    event.py
    diagnostics.py
    strings.json
    translations/en.json
    translations/it.json
    brand/icon.png
tests/
    test_parser.py
    test_observer.py
    test_config_flow.py
    test_lifecycle.py
    test_diagnostics.py
.github/workflows/
    tests.yml
```

Layout is partly implemented; remaining files are proposed. Add only when the corresponding stage needs them. Domain switchbot_lock_events; manifest config_flow true, integration_type device, iot_class local_push, Bluetooth dependency, no additional package requirements. Minimum HA version to be set from verified test environment and CI, not guessed. HACS expects a single custom_components domain, root hacs.json, manifest metadata and brand assets; see [HACS integration requirements](https://www.hacs.xyz/docs/publish/integration/). Releases optional; default-branch installs are possible after validation.

Development workflow: all changes directly on main, no routine development branch or pull request. Increment the manifest version for every testable runtime change (0.1.0, 0.2.0, etc.; patch increments for fixes), publish a matching GitHub release after offline checks, and install/update via Marketplace custom repository. Releases are normal downloadable GitHub releases, explicitly labeled experimental in their titles and notes until 1.0.0. No submission to the default catalog during testing. Pin the release/commit in test records and do not advance to new features until the previous stage has been tested. English repository docs for community use, English/Italian UI; discussions can remain Italian.

### v0.5.0 milestone

Add experimental NFC and face unlock-start notifications to the existing entity; keep keypad lock at completion and ignore latch-only motion while already unlocked. Controlled hardware validation completed; long-term and other-device reliability remain unverified. No toggle or control functionality.
