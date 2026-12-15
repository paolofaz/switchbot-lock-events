# Research — SwitchBot Lock Events

Status: preliminary experimental record, 2026-12-12. Not a protocol specification.

## Scope and provenance

Initial test hardware: SwitchBot Lock Ultra with Keypad Vision E265, Home Assistant and existing ESPHome Bluetooth proxies. The original pairing remains unchanged. Evidence below comes from recovered excerpts and summaries of the project's earlier research conversation, including user confirmations of PIN and two different fingerprint accesses. The complete transcript and original capture corpus have not yet been re-read in full; exact sample counts, firmware versions and all timestamps must be reconciled before promoting a hypothesis to supported behavior.

Public examples deliberately omit real addresses, complete advertisements, exact access times, PIN values, credential identifiers and personal names. Keep original captures private. This is diagnostic research, not an authentication mechanism.

## Experimental observations

Manufacturer payloads of 15 bytes were observed in the lock parser logs. The trailing three bytes changed in association with user-controlled actions. Offsets in this document are zero-based, relative to manufacturer payload only, not the BLE AD header or company ID.

| Controlled action | Observed pattern (credential byte redacted) | Evidence status |
| --- | --- | --- |
| Manual operation | 00 00 00 | Reported observation |
| Home Assistant command | 00 00 00 | Reported observation |
| Keypad lock | 80 00 F0 | Reported observation |
| PIN unlock | 81 XX F0 | User-confirmed correlation in one recovered cycle |
| Fingerprint unlock A | 83 XX F0 | User-confirmed correlation |
| Fingerprint unlock B | 83 YY F0 | User-confirmed distinct fingerprint; XX and YY differ in this comparison |
| NFC unlock | Not established | Untested / unavailable evidence |
| Face recognition | Not established | Untested / unavailable evidence |

XX/YY are placeholders, not actual values or a universal mapping. The same placeholder in different rows does not imply the same credential. Two experimental cycles are reported; this is one installation, not general validation. Physical door movement was reported to leave the last-access bytes unchanged. The keypad also advertises separately; its own observed payloads did not establish the access mechanism.

Matter: the recovered research reports LockState updates, but no LockOperation/operationSource in the tested keypad operations. This is not a general statement about Matter support. Ledger/history approaches requiring BLE reads are out of scope.

## Independently inspected upstream code

- [PySwitchbot lock parser](https://github.com/sblibs/pySwitchbot/blob/main/switchbot/adv_parsers/lock.py), inspected blob ede545bb871b70ffb1f9925cccaa3c289b34f60b: parse_common_data reads sequence_number from byte 6, status from byte 7, door state from byte 8 and other fields through byte 11. process_lock2 does not decode bytes 12–14.
- [PySwitchbot model dispatch](https://github.com/sblibs/pySwitchbot/blob/main/switchbot/adv_parser.py): Lock Ultra maps to process_lock2 and manufacturer ID 2409 (0x0969). This ID is shared by other SwitchBot products; it alone cannot establish the model.
- [HA 2026.11.1 native SwitchBot manifest](https://github.com/home-assistant/core/blob/2026.11.1/homeassistant/components/switchbot/manifest.json) pins PySwitchbot 3.1.0. This is a reference version, not confirmation of the test installation's current version. Check installed versions before coding.

## Hypotheses, not supported protocol claims

- Byte 12 correlates with method/action. Zero does not distinguish manual from HA. Unknown values must remain unknown.
- Byte 13 may be a credential slot or identifier, not the PIN itself or proof of a person's identity. Stability across reenrollment, power cycles and multiple credentials per person is unknown.
- Byte 14: observed F0 for keypad actions; meaning unknown. Do not interpret as authentication or validity flag.
- Byte 6 is an upstream sequence number, NOT proven to be an access-event counter. It can change during non-access state changes. Wraparound, reset, missed packets and repeated identical accesses need explicit tests.
- Persistent tail data is not a fresh event. A change alone is insufficient to prove that an unlock occurred.
- Model/firmware-specific layout, shorter payloads, advertisement availability and packet coalescing by HA/proxies must be verified.

## Validation backlog

Repeat same PIN and same fingerprint over independent lock/unlock cycles; compare distinct credentials and multiple credentials of the same person; test door-only movement, keypad locking, HA/manual transitions, auto-lock, idle, rapid repeats and already-unlocked attempts. Check restart, proxy reconnect, packet gaps and counter rollover. Test facial recognition separately only after baseline validation. No guessing unobserved values.

## Safety boundary

Advertisements are unauthenticated observations, can be missing or stale, and are not an audit trail or proof of identity. Never use them as the sole authorization to disarm an alarm or unlock a door. No replay/transmission experiments against the lock. No GATT, pairing changes, credential collection, polling or cloud requests.

## v0.2.0 corroboration

In the second controlled diagnostic trial the owner explicitly confirmed fingerprint unlock. Ten additional valid observations included two 80_xx_f0 and six 83_xx_f0 patterns, with sequence changes between successive observations. See TESTING.md. These are aggregate counts, not eight distinct keypad actions, and do not establish chronological ordering or a unique event boundary. Product scope is keypad action/method notifications only; general lock and door state remain the responsibility of native SwitchBot.

### Face trial, v0.4.1

Owner-confirmed face unlock produced three observations classified `other`, starting at unlocking and followed by unlocked and not_fully_locked; final byte category F0 and credential-byte nonzero flag false. The exact method byte was not retained in this version. No face mapping established yet.

### v0.4.2 controlled face and NFC trials

Distinct experimental face and NFC method categories were observed at motor start. In the tested already-unlocked NFC presentation the latch moved, with a different lock-state progression from a full unlock. No standalone credential presentation or toggle is established. Implement only notifications of observed locked-to-unlocking transitions, not latch-only motion or control. These observations are not authenticated proof of access.
