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
        self.assertEqual(obs.diagnostics(), {
            "received_callbacks": 6,
            "ignored_pre_start_callbacks": 2,
            "missing_manufacturer_data": 1,
            "unexpected_payload_length": 1,
            "expected_payload_length": 2,
            "live_expected_length_observed": True,
        })

    def test_native_model_metadata(self):
        self.assertEqual(native_lock_ultra_address("lock_ultra", "aa:bb:cc:dd:ee:ff"), "AA:BB:CC:DD:EE:FF")
        self.assertEqual(native_lock_ultra_address("lock_ultra", "aabbccddeeff"), "AA:BB:CC:DD:EE:FF")
        for model in ("lock_ultra_max", "lock_pro", "keypad_vision", None):
            self.assertIsNone(native_lock_ultra_address(model, "AA:BB:CC:DD:EE:FF"))
        for address in (None, "", "invalid"):
            self.assertIsNone(native_lock_ultra_address("lock_ultra", address))

    def test_new_session(self):
        obs = Observer(started=100)
        obs.observe(101, {MANUFACTURER_ID: bytes(15)})
        self.assertFalse(Observer(started=102).diagnostics()["live_expected_length_observed"])


if __name__ == "__main__":
    unittest.main()
