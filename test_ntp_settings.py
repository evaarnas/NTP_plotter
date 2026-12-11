import json
import os
import tempfile
import unittest
from unittest import mock

from ntp_settings import DEFAULT_SETTINGS, load_settings, save_settings


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "settings.json")

    def test_defaults_and_round_trip(self):
        self.assertEqual(load_settings(self.path), DEFAULT_SETTINGS)
        method = "w32tm" if os.name == "nt" else "udp"
        settings = {"percentile": 99.5, "headroom": 2.0, "method": method}
        save_settings(self.path, settings)
        self.assertEqual(load_settings(self.path), settings)

    def test_invalid_settings_are_rejected(self):
        for field, value in (
            ("percentile", 0),
            ("percentile", 101),
            ("percentile", True),
            ("headroom", 0),
            ("headroom", float("nan")),
            ("headroom", 10 ** 400),
            ("method", "unknown"),
        ):
            with self.subTest(field=field, value=value):
                settings = dict(DEFAULT_SETTINGS, **{field: value})
                with self.assertRaises(ValueError):
                    save_settings(self.path, settings)

        if os.name != "nt":
            with self.assertRaisesRegex(ValueError, "only available on Windows"):
                save_settings(self.path, dict(DEFAULT_SETTINGS, method="w32tm"))

    def test_corrupt_or_incomplete_file_is_reported(self):
        with open(self.path, "w", encoding="utf-8") as settings_file:
            settings_file.write("{")
        with self.assertRaises(json.JSONDecodeError):
            load_settings(self.path)
        with open(self.path, "w", encoding="utf-8") as settings_file:
            json.dump({"percentile": 90}, settings_file)
        with self.assertRaises(ValueError):
            load_settings(self.path)

    def test_failed_replace_preserves_previous_settings(self):
        save_settings(self.path, DEFAULT_SETTINGS)
        with mock.patch("ntp_settings.os.replace", side_effect=OSError("disk error")):
            with self.assertRaisesRegex(OSError, "disk error"):
                save_settings(self.path, dict(DEFAULT_SETTINGS, percentile=90))
        self.assertEqual(load_settings(self.path), DEFAULT_SETTINGS)
        self.assertEqual(os.listdir(self.directory.name), ["settings.json"])


if __name__ == "__main__":
    unittest.main()
