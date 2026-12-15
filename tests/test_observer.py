"""Offline tests of the pure diagnostic layer (no HA installation needed)."""

import importlib.util
from pathlib import Path
import sys
import types
import unittest

# Load pure modules without executing HA-dependent package __init__.
root = Path(__file__).resolve().parents[1] / "custom_components" / "switchbot_lock_events"
package = types.ModuleType("switchbot_lock_events")
package.__path__ = [str(root)]
sys.modules[package.__name__] = package

from switchbot_lock_events.parser import parse
from switchbot_lock_events.keypad_events import EVENT_TYPES
from switchbot_lock_events.const import MANUFACTURER_ID, SERVICE_UUIDS
from switchbot_lock_events.observer import Observer, is_lock_ultra, native_lock_ultra_address


class ObserverTests(unittest.TestCase):
    def test_model_suffix(self):
        for marker in (bytes.fromhex("0010a5b8"), bytes.fromhex("0110a5b8")):
            for suffix in (marker, marker + b"\x00"):
                self.assertTrue(is_lock_ultra({SERVICE_UUIDS[0]: b"\x80\x00" + suffix}))
        self.assertFalse(is_lock_ultra({SERVICE_UUIDS[0]: b"\x00" * 8}))
        self.assertFalse(is_lock_ultra({SERVICE_UUIDS[0]: b""}))
        self.assertFalse(is_lock_ultra({"unknown": b"\x80\x00\x00\x10\xa5\xb8"}))

    def test_observation_counts(self):
        obs = Observer(started=100)
        frame = {MANUFACTURER_ID: bytes(15)}
        obs.observe(99, frame)
        obs.observe(100, frame)
        obs.observe(101, {})
        obs.observe(102, {MANUFACTURER_ID: bytes(14)})
        obs.observe(103, frame)
        obs.observe(104, frame)
        diagnostics = obs.diagnostics()
        diagnostics.pop("keypad_diagnostics")
        diagnostics.pop("keypad_events")
        self.assertEqual(diagnostics, {
            "received_callbacks": 6,
            "ignored_pre_start_callbacks": 2,
            "missing_manufacturer_data": 1,
            "unexpected_payload_length": 1,
            "expected_payload_length": 2,
            "live_expected_length_observed": True,
            "cache_baseline_seeded": False,
            "parser": {
                "lock_state_observations": {"locked": 2},
                "door_state_observations": {"closed": 2},
                "tail_pattern_observations": {"00_00_00": 2},
                "final_byte_observations": {"00": 2},
                "nonzero_credential_byte_observations": 0,
                "sequence_changes": 0,
                "sequence_repeats": 1,
                "ignored_out_of_order_observations": 0,
            },
        })

    def test_native_model_metadata(self):
        self.assertEqual(native_lock_ultra_address("lock_ultra", "aa:bb:cc:dd:ee:ff"), "AA:BB:CC:DD:EE:FF")
        self.assertEqual(native_lock_ultra_address("lock_ultra", "aabbccddeeff"), "AA:BB:CC:DD:EE:FF")
        for model in ("lock_ultra_max", "lock_pro", "keypad_vision", None):
            self.assertIsNone(native_lock_ultra_address(model, "AA:BB:CC:DD:EE:FF"))
        for address in (None, "", "invalid"):
            self.assertIsNone(native_lock_ultra_address("lock_ultra", address))

    def test_parser(self):
        for size in (0, 12, 14, 16):
            self.assertIsNone(parse(bytes(size)))
        frame = bytearray(15)
        frame[6] = 255
        frame[7] = 0x88
        frame[8] = 0x10
        frame[12:] = bytes((0x83, 0x42, 0xF0))
        result = parse(bytes(frame))
        self.assertEqual(result.sequence, 255)
        self.assertEqual(result.lock_state, "unlocked")
        self.assertTrue(result.door_open)
        self.assertEqual(result.tail_pattern, "83_xx_f0")
        self.assertTrue(result.credential_byte_nonzero)
        self.assertFalse(hasattr(result, "credential_id"))
        frame[7] = 0x78
        frame[12] = 0xFE
        self.assertEqual(parse(bytes(frame)).lock_state, "unknown")
        self.assertEqual(parse(bytes(frame)).tail_pattern, "other")
        frame[12] = 0x83
        frame[14] = 0xFE
        self.assertEqual(parse(bytes(frame)).tail_pattern, "other")

    def test_aggregate_sequence_and_order(self):
        obs = Observer(started=100)
        frame = bytearray(15)
        frame[6] = 255
        obs.observe(101, {MANUFACTURER_ID: bytes(frame)})
        frame[6] = 0
        frame[7] = 8
        obs.observe(102, {MANUFACTURER_ID: bytes(frame)})
        obs.observe(103, {MANUFACTURER_ID: bytes(frame)})
        obs.observe(101.5, {MANUFACTURER_ID: bytes(frame)})
        counts = obs.diagnostics()["parser"]
        self.assertEqual(counts["sequence_changes"], 1)
        self.assertEqual(counts["sequence_repeats"], 1)
        self.assertEqual(counts["ignored_out_of_order_observations"], 1)
        self.assertEqual(counts["lock_state_observations"], {"locked": 1, "unlocked": 2})

    def test_keypad_trace_and_pattern_repeats(self):
        obs = Observer(started=100)
        frame = bytearray(15)
        def feed(seq, method, status=0):
            frame[6] = seq
            frame[7] = status << 3
            frame[12:] = bytes((method, 0x42 if method == 0x83 else 0, 0xf0 if method else 0))
            obs.observe(101 + seq, {MANUFACTURER_ID: bytes(frame)})
        feed(1, 0x83)  # stale method at startup is baseline only
        feed(2, 0x83)
        feed(3, 0)
        feed(4, 0x80)
        feed(5, 0x80)
        feed(6, 0x83, 3)
        feed(7, 0x83, 1)
        feed(8, 0x83, 1)
        feed(9, 0)
        feed(10, 0x83, 1)
        data = obs.diagnostics()["keypad_diagnostics"]
        self.assertEqual(data["pattern_run_starts"], {"locked": 1, "fingerprint_unlocked": 2})
        self.assertEqual(data["repeated_keypad_patterns"], 4)
        self.assertEqual(data["trace"][0]["reason"], "baseline")
        self.assertIsNone(data["trace"][0]["candidate"])
        self.assertEqual(data["trace"][-1]["candidate"], "fingerprint_unlocked")
        self.assertNotIn("credential_id", data["trace"][-1])
        for seq in range(11, 80):
            feed(seq, 0x83, 1)
        self.assertEqual(len(obs.diagnostics()["keypad_diagnostics"]["trace"]), 50)

    def test_keypad_trace_unknown_and_invalid_boundary(self):
        obs = Observer(started=100)
        frame = bytearray(15)
        for seq, method in ((1, 0), (2, 0xfe), (3, 0x83)):
            frame[6] = seq
            frame[12:] = bytes((method, 0, 0xf0 if method else 0))
            obs.observe(100 + seq, {MANUFACTURER_ID: bytes(frame)})
        obs.observe(104, {})
        frame[6] = 5
        frame[12:] = bytes((0x80, 0, 0xf0))
        obs.observe(105, {MANUFACTURER_ID: bytes(frame)})
        data = obs.diagnostics()["keypad_diagnostics"]
        self.assertEqual(data["pattern_run_starts"], {})
        self.assertEqual(data["trace"][-1]["reason"], "baseline")

    def test_debug_summary_is_compact_and_retains_last_candidate(self):
        obs = Observer(started=100)
        frame = bytearray(15)
        self.assertIsNone(obs.debug_summary()["last_candidate"])
        self.assertIsNone(obs.debug_summary()["last_pattern"])
        for seq, method in ((1, 0), (2, 0x80), (3, 0x80), (4, 0x83), (5, 0)):
            frame[6] = seq
            frame[12:] = bytes((method, 0x42 if method == 0x83 else 0, 0xf0 if method else 0))
            obs.observe(100 + seq, {MANUFACTURER_ID: bytes(frame)})
        obs.observe(106, {})
        data = obs.debug_summary()
        self.assertEqual(obs.received, 6)
        self.assertEqual(data["valid_length_callbacks"], 5)
        self.assertEqual(data["ignored_callbacks"], 1)
        self.assertEqual(data["candidate_locked"], 1)
        self.assertEqual(data["candidate_fingerprint_unlocked"], 1)
        self.assertEqual(data["candidate_pin_unlocked"], 0)
        self.assertEqual(data["last_candidate"], "fingerprint_unlocked")
        self.assertEqual(data["last_pattern"], "00_00_00")
        self.assertNotIn("trace", data)
        self.assertNotIn("credential_id", data)
        self.assertEqual(Observer(started=200).debug_summary()["candidate_locked"], 0)

    def test_confirmed_keypad_operations(self):
        obs = Observer(started=100)
        frame = bytearray(15)
        # Synthetic sequence representing the observed transition types.
        actions = [(6, 0), (2, 0x80), (0, 0x80),
                   (3, 0x83), (1, 0x83), (6, 0x83),
                   (2, 0), (0, 0), (3, 0x83), (1, 0x83), (6, 0x83),
                   (2, 0x80), (0, 0x80), (3, 0x81), (1, 0x81), (6, 0x81)]
        events = []
        for i, (state, method) in enumerate(actions, 1):
            frame[6] = i
            frame[7] = state << 3
            frame[12:] = bytes((method, 0x42 if method in (0x81, 0x83) else 0, 0xf0 if method else 0))
            event = obs.observe(100 + i, {MANUFACTURER_ID: bytes(frame)})
            if event:
                events.append(event)
            self.assertIsNone(obs.observe(100 + i + 0.1, {MANUFACTURER_ID: bytes(frame)}))
        self.assertEqual(events, ["locked", "fingerprint_unlocking", "fingerprint_unlocked",
                                  "fingerprint_unlocking", "fingerprint_unlocked", "locked",
                                  "pin_unlocking", "pin_unlocked"])
        self.assertEqual(obs.diagnostics()["keypad_events"]["confirmed_operations"],
                         {"locked": 2, "fingerprint_unlocked": 2, "pin_unlocked": 1, "nfc_unlocked": 0, "face_unlocked": 0})

    def test_start_notifications_and_startup_gap_guards(self):
        def run(rows):
            obs = Observer(started=100)
            result = []
            for t, seq, state, method in rows:
                frame = bytearray(15)
                frame[6] = seq
                frame[7] = state << 3
                frame[12:] = bytes((method, 0x42 if method == 0x83 else 0, 0xf0 if method else 0))
                event = obs.observe(t, {MANUFACTURER_ID: bytes(frame)})
                if event:
                    result.append(event)
            return result
        self.assertEqual(run([(101, 1, 3, 0x83), (102, 2, 1, 0x83)]), [])
        self.assertEqual(run([(101, 1, 0, 0), (102, 3, 3, 0x83), (103, 4, 1, 0x83)]), [])
        self.assertEqual(run([(101, 1, 0, 0), (102, 2, 3, 0x83), (103, 3, 5, 0x83), (104, 4, 1, 0x83)]), ["fingerprint_unlocking"])
        self.assertEqual(run([(101, 1, 0, 0), (102, 2, 3, 0x83), (120, 3, 1, 0x83)]), ["fingerprint_unlocking"])
        self.assertEqual(run([(101, 1, 0, 0), (102, 2, 3, 0x83), (99, 3, 1, 0x83), (103, 3, 1, 0x83)]), ["fingerprint_unlocking"])
        self.assertEqual(run([(101, 1, 0, 0), (102, 2, 3, 0), (103, 3, 1, 0)]), [])
        self.assertEqual(run([(101, 255, 0, 0), (102, 0, 3, 0x83), (103, 1, 1, 0x83)]), ["fingerprint_unlocking", "fingerprint_unlocked"])

    def test_unlock_notification_at_motion_start_and_timing(self):
        obs = Observer(started=100)
        frame = bytearray(15)
        def feed(t, seq, state, method):
            frame[6] = seq
            frame[7] = state << 3
            frame[12:] = bytes((method, 0x42 if method == 0x83 else 0, 0xf0 if method else 0))
            return obs.observe(t, {MANUFACTURER_ID: bytes(frame)})
        self.assertIsNone(feed(101, 1, 0, 0))
        self.assertEqual(feed(102, 2, 3, 0x83), "fingerprint_unlocking")
        self.assertEqual(obs.debug_summary()["confirmed_operations"]["fingerprint_unlocked"], 0)
        self.assertIsNone(feed(102.1, 2, 3, 0x83))
        self.assertEqual(feed(104.25, 3, 1, 0x83), "fingerprint_unlocked")
        self.assertIsNone(feed(104.3, 3, 1, 0x83))
        data = obs.debug_summary()
        self.assertEqual(data["confirmed_operations"]["fingerprint_unlocked"], 1)
        self.assertEqual(data["started_operations"]["fingerprint_unlocking"], 1)
        self.assertEqual(data["unlock_motion_duration_ms"], {"samples": 1, "last": 2250, "min": 2250, "max": 2250})
        self.assertIsNone(feed(105, 4, 6, 0x83))

    def test_unknown_method_code_is_diagnostic_only(self):
        obs = Observer(started=100)
        frame = bytearray(15)
        frame[7] = 3 << 3
        frame[12:] = bytes((0xFE, 0x42, 0xF0))
        self.assertIsNone(obs.observe(101, {MANUFACTURER_ID: bytes(frame)}))
        row = obs.diagnostics()["keypad_diagnostics"]["trace"][0]
        self.assertEqual(row["tail_pattern"], "other")
        self.assertEqual(row["method_code"], "fe")
        self.assertTrue(row["credential_byte_nonzero"])
        self.assertNotIn("credential_id", row)
        self.assertEqual(obs.debug_summary()["last_method_code"], "fe")
        self.assertIsNone(parse(bytes(15)).method_code)

    def test_cache_baseline_only_and_first_keypad_lock(self):
        obs = Observer(started=100)
        frame = bytearray(15)
        frame[6] = 8
        frame[7] = 6 << 3
        self.assertTrue(obs.seed_cache(95, {MANUFACTURER_ID: bytes(frame)}))
        self.assertEqual(obs.received, 0)
        self.assertEqual(obs.diagnostics()["keypad_diagnostics"]["trace"], [])
        self.assertTrue(obs.diagnostics()["cache_baseline_seeded"])
        self.assertFalse(obs.seed_cache(96, {MANUFACTURER_ID: bytes(frame)}))
        frame[6] = 9
        frame[7] = 2 << 3
        frame[12:] = bytes((0x80, 0, 0xF0))
        self.assertIsNone(obs.observe(101, {MANUFACTURER_ID: bytes(frame)}))
        frame[6] = 10
        frame[7] = 0
        self.assertEqual(obs.observe(102, {MANUFACTURER_ID: bytes(frame)}), "locked")

    def test_cache_rejects_stale_future_moving_and_invalid(self):
        obs = Observer(started=100)
        frame = bytearray(15)
        self.assertFalse(obs.seed_cache(69, {MANUFACTURER_ID: bytes(frame)}))
        self.assertFalse(obs.seed_cache(101, {MANUFACTURER_ID: bytes(frame)}))
        self.assertFalse(obs.seed_cache(95, {}))
        self.assertFalse(obs.seed_cache(95, {MANUFACTURER_ID: bytes(14)}))
        frame[7] = 3 << 3
        self.assertFalse(obs.seed_cache(95, {MANUFACTURER_ID: bytes(frame)}))
        frame[7] = 0
        frame[12:] = bytes((0xFE, 0, 0xF0))
        self.assertFalse(obs.seed_cache(95, {MANUFACTURER_ID: bytes(frame)}))
        self.assertFalse(obs.cache_baseline_seeded)

    def test_face_nfc_and_latch_only_motion(self):
        obs = Observer(started=100)
        frame = bytearray(15)
        def feed(seq, state, method, nonzero=False):
            frame[6] = seq
            frame[7] = state << 3
            frame[12:] = bytes((method, 0x42 if nonzero else 0, 0xF0))
            return obs.observe(100 + seq, {MANUFACTURER_ID: bytes(frame)})
        # Synthetic transitions, not captured frames or credential values.
        self.assertIsNone(feed(1, 0, 0x80))
        self.assertEqual(feed(2, 3, 0x86), "face_unlocking")
        self.assertEqual(feed(3, 1, 0x86), "face_unlocked")
        self.assertIsNone(feed(4, 6, 0x86))
        self.assertIsNone(feed(5, 2, 0x80))
        self.assertEqual(feed(6, 0, 0x80), "locked")
        self.assertEqual(feed(7, 3, 0x82, True), "nfc_unlocking")
        self.assertEqual(feed(8, 1, 0x82, True), "nfc_unlocked")
        self.assertIsNone(feed(9, 6, 0x82, True))
        # A second presentation on an already unlocked lock is not a new unlock.
        self.assertIsNone(feed(10, 3, 0x82, True))
        self.assertIsNone(feed(11, 6, 0x82, True))
        # A changed method on an already unlocked lock is also not a new unlock.
        self.assertIsNone(feed(12, 3, 0x86))
        self.assertIsNone(feed(13, 6, 0x86))
        # The next actual lock/unlock pair must still be recognized.
        self.assertIsNone(feed(14, 2, 0x80))
        self.assertEqual(feed(15, 0, 0x80), "locked")
        self.assertEqual(feed(16, 3, 0x82, True), "nfc_unlocking")
        self.assertEqual(feed(17, 1, 0x82, True), "nfc_unlocked")
        data = obs.diagnostics()["keypad_events"]
        self.assertEqual(data["started_operations"]["nfc_unlocking"], 2)
        self.assertEqual(data["started_operations"]["face_unlocking"], 1)
        self.assertEqual(data["confirmed_operations"]["nfc_unlocked"], 2)
        self.assertEqual(data["confirmed_operations"]["face_unlocked"], 1)
        self.assertEqual(data["confirmed_operations"]["locked"], 2)
        self.assertEqual(data["cancelled_operations"], 0)

    def test_completion_requires_uninterrupted_pending_operation(self):
        def frame(seq, state, method=0x83):
            payload = bytearray(15)
            payload[6] = seq
            payload[7] = state << 3
            payload[12:] = bytes((method, 0x42 if method in (0x81, 0x82, 0x83) else 0,
                                  0xf0 if method else 0))
            return {MANUFACTURER_ID: bytes(payload)}

        for label, barrier, final_time, final_seq in (
            ("sequence gap", None, 103, 4),
            ("timeout", None, 118, 3),
            ("missing data", (102.5, {}), 103, 3),
            ("bad length", (102.5, {MANUFACTURER_ID: bytes(14)}), 103, 3),
            ("out of order", (101.5, frame(3, 3)), 103, 3),
            ("motor stopped", (102.5, frame(3, 5)), 103, 4),
            ("different method", (102.5, frame(3, 3, 0x81)), 103, 4),
            ("unknown method", (102.5, frame(3, 3, 0xfe)), 103, 4),
        ):
            with self.subTest(label=label):
                obs = Observer(started=100)
                self.assertIsNone(obs.observe(101, frame(1, 0, 0)))
                self.assertEqual(obs.observe(102, frame(2, 3)), "fingerprint_unlocking")
                if barrier:
                    self.assertIsNone(obs.observe(*barrier))
                self.assertIsNone(obs.observe(final_time, frame(final_seq, 1)))
                report = obs.diagnostics()["keypad_events"]
                self.assertEqual(report["confirmed_operations"]["fingerprint_unlocked"], 0)

        # A fresh session observing just the completion cannot reconstruct a start.
        restarted = Observer(started=102)
        self.assertIsNone(restarted.observe(103, frame(3, 1)))
        self.assertIsNone(restarted.observe(104, frame(4, 1)))
        self.assertEqual(restarted.diagnostics()["keypad_events"]["confirmed_operations"]["fingerprint_unlocked"], 0)

    def test_event_types_and_translations(self):
        import json
        expected = {"locked", "pin_unlocking", "fingerprint_unlocking", "nfc_unlocking",
                    "face_unlocking", "pin_unlocked", "fingerprint_unlocked", "nfc_unlocked",
                    "face_unlocked"}
        self.assertEqual(set(EVENT_TYPES), expected)
        self.assertEqual(len(EVENT_TYPES), len(expected))
        for path in ("strings.json", "translations/en.json", "translations/it.json"):
            labels = json.loads((root / path).read_text())["entity"]["event"]["keypad"]["state_attributes"]["event_type"]["state"]
            self.assertEqual(set(labels), expected)
        report = Observer(started=100).diagnostics()["keypad_events"]
        self.assertEqual(set(report["started_operations"]), {e for e in expected if not e.endswith("_unlocked")})
        self.assertEqual(set(report["confirmed_operations"]), {e for e in expected if not e.endswith("_unlocking")})

    def test_new_session(self):
        obs = Observer(started=100)
        obs.observe(101, {MANUFACTURER_ID: bytes(15)})
        self.assertFalse(Observer(started=102).diagnostics()["live_expected_length_observed"])


if __name__ == "__main__":
    unittest.main()
