# Development roadmap

Status: planning only; not installable. No releases or tags yet.

## Non-negotiable constraints

Passive consumption of Home Assistant's Bluetooth stream only. No extra BLE connection, scanner, active scan request, GATT, polling, pairing change, native integration modification, cloud account or control services. Existing ESPHome proxies and native SwitchBot remain unchanged. No use of unauthenticated observations as sole authorization to disarm an alarm. All runtime changes require offline tests and real-installation acceptance before advancing.

## Stages

| Stage | Scope | Exit gate |
| --- | --- | --- |
| 0 — research | RESEARCH, ROADMAP, TESTING, architecture | Reconcile source gaps and agree on diagnostic scope |
| 0.1.0-dev A | Config flow and passive address-filtered listener; memory-only aggregate diagnostics; unload | Receives existing advertisements, no extra radio operations, no native regression |
| 0.1.0-dev B | Pure parser for known layout; safe unknown/short-packet handling; diagnostic observations only | Synthetic tests and real observations agree |
| 0.1.0-dev C | Baseline, duplicate/gap handling and candidate correlation diagnostics; no access event API | Restart/reload, multi-proxy and repeated-credential tests pass |
| 0.1.0 | Minimal diagnostic integration, HACS packaging | All TESTING gates pass; owner agrees to publish |
| Later | Event entity, credential mapping, facial recognition and additional models only after validation | Separate evidence and acceptance per feature |

No release date assumed. A failure stops progression; remove/disable the custom integration and retest native baseline. Prefer conservative missed candidates over false access claims. No event reconstruction after downtime.

## Architecture decision

Use HA's [public Bluetooth API](https://developers.home-assistant.io/docs/core/bluetooth/api/), not PySwitchbot internals or direct Bleak access.

1. User-initiated config flow selects an observed Lock Ultra from HA's existing cache (async_discovered_service_info with connectable=False) or enters its address manually. Verify model with available evidence; otherwise reject/mark unsupported rather than guess. Never trigger an active scan. One entry per normalized address; no credentials or keypad pairing data.
2. Register async_register_callback for the selected address, with connectable=False and BluetoothScanningMode.PASSIVE. Confirm exact API signature against the target HA version. This consumes the shared stream from local adapters and ESPHome proxies without requesting an active scan or connections. Other integrations may independently use active scanning.
3. Validate manufacturer ID, model evidence and length before a pure parser sees the payload. Unknown/short layouts are ignored or counted, never coerced. Address filtering alone is not model validation. If model metadata is absent in a later frame, use only a previously validated session context; never assume any other device is compatible.
4. Per-config-entry in-memory observer; cheap synchronous callbacks, bounded state, no blocking work, no periodic polling. Use HA timestamps/monotonic age after verifying semantics. Optional async_track_unavailable with connectable=False; cancel registrations on unload using entry.async_on_unload.
5. Diagnostic export via diagnostics.py: aggregate counts of received callbacks, valid/unsupported layouts, duplicate observations and baseline status; redact address, raw payload, credential IDs, names, source identifiers and detailed access times. No log spam. No automatic history of credentials, event bus emission or control entity in 0.1.0.

### Conservative observation state machine

UNSYNCED -> BASELINE -> OBSERVING; any gap, unavailable/reload, reset or ambiguous ordering returns to UNSYNCED. First valid observation seeds baseline only (including cached packets delivered during registration). A live fresh packet must be distinguished from cache before any future event work. Duplicate payload/state observations across proxies do not represent multiple operations. Keep bounded per-device recent signatures; exclude RSSI and proxy source from logical identity. Do not deduplicate by credential alone or assume every sequence advance is an access. Changes in byte 6, lock state and tail are diagnostic signals; correlate only after repeated tests. No synthetic missing events. Wrap, reset, out-of-order and ambiguous repeats remain uncertain until validated. The stack may suppress repeated identical frames; callback count is not radio packet count. No exact-once delivery promise.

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

Files are proposed, not implemented. Add only when the corresponding stage needs them. Domain switchbot_lock_events; manifest config_flow true, integration_type device, iot_class local_push, Bluetooth dependency, no additional package requirements. Minimum HA version to be set from verified test environment and CI, not guessed. HACS expects a single custom_components domain, root hacs.json, manifest metadata and brand assets; see [HACS integration requirements](https://www.hacs.xyz/docs/publish/integration/). Releases optional; default-branch installs are possible after validation.

Development workflow: documentation on main; use a development branch for runtime experiments, pin tested commits, no premature releases. Keep main free of unvalidated runtime code. Test via a controlled manual copy of a pinned development revision if HACS cannot install it safely before merge; final distribution through HACS. English repository docs for community use, English/Italian UI; discussions can remain Italian.
