# SwitchBot Lock Events

**Experimental 0.x releases — for controlled testing, not stable.**

A passive companion to Home Assistant's native SwitchBot Bluetooth integration. Initial target: SwitchBot Lock Ultra with Keypad Vision E265. This stage counts HA advertisement callbacks and aggregates known state fields and experimental trailing-byte patterns. Adds a bounded sanitized ordered diagnostic trace and experimental pattern-run counts. One experimental keypad EventEntity and no control entities. An optional disabled-by-default diagnostic sensor displays compact live counters.

No extra scanner, active scan request, Bluetooth connection, GATT, polling, cloud calls, pairing changes or shared cache mutation. Uses HA Bluetooth callbacks (PASSIVE, connectable=False, replay disabled); config flow reads existing native device metadata and the Bluetooth cache. Other integrations retain their existing scanning and connection behavior.

## Version 0.4.0

Target API inspected: HA Core 2026.11.1. No older-version support claimed. Install through Home Assistant Settings > Marketplace: add `https://github.com/paolofaz/switchbot-lock-events` as a custom repository, category Integration, then install release v0.4.0 and restart Home Assistant if requested. Use Marketplace updates for subsequent versions. Follow TESTING.md. Do not replace the native SwitchBot integration.

Add the integration through Settings > Devices & services > Add integration > SwitchBot Lock Events. Select a Lock Ultra already configured in the native SwitchBot Bluetooth integration or recognized in the existing cache. The native configuration is read only for its model and Bluetooth address; no credentials are read or copied. If not listed, check the native integration. No active scanning or manual address fallback.

Download integration diagnostics before and after a normal authorized lock/unlock. It contains aggregate callback/parser counts and up to 50 sanitized observations in order; no raw payload, address, PIN, credential ID or event timestamps. A count is not an access event or a count of all RF advertisements. Counters and trace reset on reload/restart. The trace contains lock/door bits and method categories but no actual credential values, source addresses or timestamps. Pattern-run starts are hypotheses, not confirmed successful operations. The product output is a single keypad EventEntity. Only experimentally recognized keypad lock, fingerprint and PIN operations generate events. Remove/disable only this custom integration to roll back.

Never use unauthenticated BLE data as sole authorization to disarm an alarm or unlock a door.

All 0.x versions are experimental test builds. Version 1.0.0 will be the first stable release after real-installation acceptance. GitHub releases are created only after offline checks pass; those checks do not prove compatibility on a real installation.

See [RESEARCH](RESEARCH.md), [ROADMAP](ROADMAP.md) and [TESTING](TESTING.md).

## Optional debug sensor

Enable the disabled diagnostic entity under Settings > Devices & services > SwitchBot Lock Events > entities. The sensor state is the callback count since setup. Attributes include the last candidate, pattern, sequence delta, reason and candidate counts. Candidates are experimental, not confirmed actions. The full 50-row trace stays in downloaded diagnostics, not sensor attributes. No polling or second BLE subscription. Disabling the sensor does not disable observation. If enabled, HA Recorder can persist sensor states/attributes; optionally exclude this entity from Recorder to keep live testing data out of history. Counters reset on integration reload or HA restart.

## Experimental keypad event entity

One event entity per configured lock, with event_type locked, fingerprint_unlocked or pin_unlocked. A new pattern must appear with the expected motor transition and a consecutive matching terminal-state observation within 15 seconds. The window is evaluated only on incoming callbacks; no timer or polling. Gaps, failed transitions, missing observations and startup baselines may suppress real events rather than invent them. The 15-second confirmation window is provisional, not validated across firmware or reception conditions. The entity can restore its last timestamp/type through normal HA behavior; no new event is triggered by our code on restore. Automation triggers must distinguish restored/unknown states from new observations. This is not a trusted security signal. NFC and face are not supported yet. Diagnostics distinguish pattern candidates, confirmed operations and events delivered to the enabled entity.
