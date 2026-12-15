# Testing and acceptance

Status: planned tests, not executed. The research observations are recorded separately in RESEARCH.md.

## Before installing any code

- Record HA Core, ESPHome proxy and lock/keypad firmware versions, HA installation type, native integration status and number of proxies. Do not publish identifying details.
- Keep a working physical entry method and test while someone is home. Do not change pairing or firmware for testing. Keep existing alarm safeguards; no automations based on this integration.
- Back up HA configuration. Establish native baseline: state updates and normal authorized manual/keypad/HA operations, response delays and existing Bluetooth warnings. Use ordinary authorized access only.
- Record commit SHA and baseline measurements privately. Install only the specified experimental GitHub release via Marketplace; record its version and commit.

## Offline test gates

| Case | Expected result |
| --- | --- |
| Known synthetic 15-byte frame | Valid observation; no raw credential disclosure |
| Missing manufacturer data; wrong ID/model; short or unsupported length | Ignore/count safely, no exception |
| Unknown tail or status | Unknown observation, no guessed meaning |
| Duplicate frame from one/multiple proxies | No duplicate logical observation |
| Sequence changes with unchanged access metadata | No inferred new access |
| Same credential across separate operations | Not permanently suppressed by credential-only deduplication |
| Missing/out-of-order frames, wrap or device reset | Ambiguous / resync; no invented access |
| Cached frame at setup or first frame after restart/reload | Baseline only |
| Unavailable then reconnect | Rebaseline, no stale access |
| Duplicate config entry, invalid address, unsupported model | Reject safely |
| Setup failure, unload, reload | All subscriptions cancelled; no callback leak |
| Privacy | Diagnostics/logs contain no raw payload, addresses, identities or credential identifiers |
| Passive boundary | Mock registration requires PASSIVE and connectable=False; no client/scan/poll/GATT calls |

Use synthetic fixtures and mocked HA Bluetooth callbacks. Test against the target HA version and supported Python. Unit tests do not establish radio coverage or real-life coexistence.

## Real-installation test protocol (one stage at a time)

| ID | Action | Acceptance |
| --- | --- | --- |
| R01 | Install and configure via UI; idle 10 minutes | Listener receives valid callbacks; no new native errors or connection requests |
| R02 | Native HA lock/unlock and manual lock/unlock, at least 3 cycles each | Native behavior unchanged; no unsupported access attribution |
| R03 | Keypad lock, PIN unlock and fingerprint A/B, at least 3 cycles each | Observed patterns compared with actual action privately |
| R04 | Repeat same credential in separate cycles; alternate credentials | Record whether distinct operations can be distinguished |
| R05 | Move door only; idle; auto-lock if already configured | No access candidates solely from unrelated changes |
| R06 | Observe with existing multiple proxies | No duplicate logical observation from source changes |
| R07 | Reload custom entry, then planned HA restart | No old access promoted; new baseline; native resumes normally |
| R08 | Observe natural reception gap/reconnect; simulate gaps offline first | No inferred missing event, conservative resync |
| R09 | Disable/remove custom entry | Listener ceases, native integration unaffected |
| R10 | Normal use for at least 24 hours | No unexplained native regression, errors, resource growth or false access claims |

Do not deliberately disconnect working proxies, power-cycle the lock or force counter wrap in the production setup just to test. Prefer synthetic tests and naturally observed transitions. Facial recognition, NFC and other methods are later research, not current pass criteria.

## Recording and privacy

Private worksheet: test ID, tested commit, versions, relative time, intended action, pseudonymous credential A/B (never PIN or biometric material), expected native state, actual native state, callback/observation counts, candidate outcome, errors, pass/fail. Public reports: aggregates and synthetic or sanitized examples only, no MAC, complete raw frames, exact access timestamps, home layout, names or credential identifiers. Native debug logs may contain raw data; do not enable broadly or paste publicly. No access history exported by default.

## Stop / rollback criteria

Stop if native lock commands or state updates regress, additional BLE connection/scan activity is attributable to the custom component, callbacks leak, unexpected errors occur, or stale/duplicate access is inferred. Disable/remove the custom integration only; restore the previous custom-component revision and restart HA if necessary. Do not remove the native SwitchBot integration or re-pair devices. Verify native baseline before continuing.

## Release gate

Experimental 0.x releases require passing applicable offline checks and clear release notes. Real-installation tests happen after installation through Marketplace; record results before advancing. Stable 1.0.0 requires all applicable offline and real checks recorded, privacy review, Marketplace packaging validation, no unsupported features enabled and owner agreement. An observation is not authentication; no alarm-disarm automation is part of testing.

## Experimental results (2026-12-12)

- v0.1.0: initial discovery failed due to the restrictive cache model-marker requirement.
- v0.1.1: HA Container 2026.12.2 / Python 3.14.10; configuration and diagnostics succeeded. Five fresh callbacks with expected 15-byte payloads after a Bluetooth lock/unlock trial, no missing/short data or stale callbacks. Owner reported native operation appeared normal. Limited smoke test only, not the full coexistence or restart gate.
- v0.2.0: initial parser smoke test on HA Container 2026.12.2 passed. Controlled sequence: manual unlock, door open, door close, Bluetooth lock. Six fresh 15-byte observations: locked 2, not_fully_locked 3, locking 1; door closed 5, open 1; trailing pattern 00_00_00 in all six; five sequence changes, no repeats, stale or out-of-order observations. No issues in diagnostics. Aggregates cannot establish chronological order or prove manual unlock maps exclusively to not_fully_locked; this association requires isolated confirmation. No keypad attribution, deduplication, or long-term coexistence gate completed. Next: isolated keypad fingerprint trial and comparison of aggregate deltas.

- v0.2.0: second controlled trial, same running session: manual unlock, door open/close, keypad lock, keypad unlock, door close, manual lock. Ten additional expected-length callbacks (16 cumulative). Delta: locked +2, not_fully_locked +5, locking +1, unlocking +1, unlocked +1; door closed +9, open +1; tail 00_00_00 +2, 80_xx_f0 +2, 83_xx_f0 +6; six nonzero credential-byte observations; ten sequence changes relative to previous snapshot, no sequence repeats, stale or out-of-order observations. No issues in report. Owner subsequently confirmed the keypad unlock used a fingerprint. This corroborates the 83_xx_f0 pattern association but does not prove a per-packet access event. Multiple observations with the same tail category during one reported keypad unlock support the need for stateful correlation rather than counting sequence changes as accesses. Aggregate snapshots cannot establish ordering or whether the underlying credential byte was identical in all six observations. Next: bounded, privacy-preserving ordered diagnostic trace to validate keypad-only event gating before enabling access events.

## Keypad-only product acceptance

One EventEntity per lock. Confirm exactly one notification per distinct observed keypad lock/unlock for validated methods under tested reception conditions. Manual operation, HA/Bluetooth commands, door movement, repeated stale metadata, idle, restart and reload must emit none. Repeat same-method unlocks separated by a genuine new operation; verify neither duplicate suppression nor startup baseline masks subsequent valid observed operations. Record missing/ambiguous observations honestly; BLE reception does not guarantee delivery. NFC and facial recognition are unsupported until tested. No duplicated lock or door state entity, no alarm automation.

## v0.3.0 diagnostic trial

The trace shows only the latest 50 accepted observations, relative ordinal, sequence delta, state bits, redacted tail category and experimental pattern-run start. A first observation after startup/invalid data is a baseline. No actual HA event is emitted. Compare the trace with isolated ordinary keypad lock and fingerprint unlock, then manual/HA operations and repeated same-method unlocks. Pattern change alone is not proof of success; same-pattern consecutive operations or stale metadata after gaps may not be distinguishable. Use findings to refine minimal correlation before implementing EventEntity. Export is private diagnostic data; share sanitized excerpts only. NFC/face patterns remain unknown.

## v0.3.1 optional diagnostic sensor

Verify the entity is disabled by default, can be enabled without re-adding the integration, updates only on received Bluetooth callbacks, exposes compact counters matching downloaded diagnostics, and can be disabled or unloaded without affecting the passive observer. It has no trace or exact credential values. Recorder may persist attributes if enabled; exclude the entity from Recorder if desired. v0.3.0 real correlation trials are still pending; use this release for those same trials.

## v0.3.1 keypad correlation trial (2026-12-15)

16 valid ordered callbacks, one baseline, 15 consecutive sequence advances, eight repeated keypad patterns and exactly five expected candidates (two locks, two fingerprint unlocks, one PIN unlock). Each keypad candidate began with locking/unlocking and was followed by the corresponding locked/unlocked state. One observed non-keypad lock transition had a zero tail; owner also used Apple Home, but transport and exact attribution are not proven. Final reported lock and door-open transitions were not present in the trace; do not infer full reception. No issue in report. Same fingerprint repeated after an observed non-keypad lock was independently recognized.

## v0.4.0 event trial

Confirm one new EventEntity timestamp per observed completed keypad action and zero new events for manual/app/HA operations, door-only movement or repeated patterns. Compare confirmed_operations and delivered_events in diagnostics. First observation after setup is baseline; no replay. Verify reload/restart without producing a new timestamp (HA may restore the old one). Repeat fingerprint and PIN, and test normal reception gaps without forcing a connection. Initial conservative policy needs consecutive sequence transitions and observed motor completion within 15 seconds; missing packets may cause missed events. No security-sensitive automation. Real HA entity lifecycle and long-term coexistence remain unverified.

### First v0.4.0 real diagnostic result (2026-12-15)

HA Container 2026.12.2, 15 valid callbacks, four candidates and four confirmed/delivered events (two locks, one PIN unlock, one fingerprint unlock), ten repeated keypad patterns, no cancelled or pending operations and no reported issues. Ordered trace also shows an initial fingerprint-pattern unlocking/unlocked pair suppressed by startup baseline; actual user action sequence not yet confirmed. Later door open/close observations with persistent fingerprint pattern generated no extra event. Sequence deltas of 194 and 2 were observed outside the confirmed motor transition pairs; their cause is unknown. This demonstrates event delivery to the registered listener, not full coverage or independently verified UI history. Next investigate baseline seeding from fresh cached data without replay, and test reload/first operation, non-keypad controls and unclassified methods. No security-sensitive automation.

## v0.4.1 early unlock notification

Owner confirmed the suppressed startup operation in v0.4.0 was a real fingerprint unlock. Startup baseline remains conservative in this release. Verify one notification at observed unlock motor start, no second event on completion, lock still only after completion, and separate confirmation/cancellation counters. Compare aggregate motion duration milliseconds across normal trials. These measure observed BLE motor-state intervals, not guaranteed lead time before a physical door opens. Failed or missing completion can follow an early notification. No alarm-disarm tests or reliance on this unauthenticated signal for authorization.

## v0.4.2 unknown method and cache baseline trial

v0.4.1 real face trial: five valid callbacks, initial keypad lock suppressed by startup baseline (owner confirmed), followed by an owner-confirmed face unlock with three `other` observations, F0 final byte and zero credential-byte flag. Exact method code unavailable in that version. Repeat isolated face and NFC trials with the new method-code diagnostic; no unknown methods emit events. At setup a known stable cached observation no older than 30 seconds may seed event context without replay; check `cache_baseline_seeded`, first operation and no new timestamp on reload. Cache availability on cold boot is not guaranteed. Compare timing for known unlocks and keep security authorization independent.

## v0.5.0 NFC and face mapping

Real v0.4.2 tests confirmed the cache-seeded first PIN notification and a subsequent keypad lock. Controlled face and NFC trials revealed distinct method categories. A repeated NFC presentation with the lock already unlocked operated the latch, producing unlocking then not_fully_locked observations, without a new locked-to-unlocked transition. Add regression coverage for face/NFC motion starts, completion without duplicate events, intervening keypad lock and suppression of latch-only motion. The existing sequence/baseline checks remain. No automatic locking, toggle, alarm control or security authorization is implemented. Test on hardware with all five event types, then repeat NFC while already unlocked. Cache baseline may still be unavailable after a cold start.

## v0.5.0 acceptance and v1.0.0 upgrade

Owner accepted the controlled trial: 21 valid callbacks, cache baseline seeded, seven delivered events (three keypad locks, one each of PIN, fingerprint, NFC and face), all seven observed completions, no pending/cancelled operations, no reported issues. Repeated NFC latch motion produced no extra event. Four observed unlock motion intervals ranged from 4548 to 5548 ms. A modulo sequence delta of 194 was observed outside confirmed motor pairs; cause unknown. These results establish the tested path, not long-term reliability or security authorization. Owner requested 1.0.0 and removal of the diagnostic sensor. Upgrade smoke test: same event entity ID, old sensor no longer registered, JSON diagnostics still available, native integration still works, no new event on restore, one authorized keypad notification. Cold boot with no usable cache and other hardware remain unverified.

## v1.2.0 keypad unlock completion notifications

Scope: expose the matching, already correlated unlock completion as a distinct event on the existing entity. Keep the four `*_unlocking` start events and `locked` semantics unchanged. No general lock-state events, credential data or control services.

Offline acceptance: one start and one observed completion for each method; no completion after ambiguous sequence, missing or stale data, interrupted movement, timeout, restart without pending context or latch-only operation. Duplicate completion packets produce no further event. Verify all nine event types have labels in both languages and started/confirmed diagnostic counters retain their existing meaning. `delivered_events` now counts both phases, not distinct operations.

Real-installation acceptance (pending): update through HACS, restart HA and verify the same entity ID and existing start-only trigger using a non-security-sensitive test action. For each of PIN, fingerprint, NFC and face, observe the start then the completion label when the motor reaches unlocked; verify one event of each type in history. Confirm keypad locking still produces only `locked`, and already-unlocked latch motion, door movement and non-keypad actions produce no new keypad events. Review diagnostics for matching starts/completions, no unexpected events or native regressions. Do not rely on these signals as authorization.
