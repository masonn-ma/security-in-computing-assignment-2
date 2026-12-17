"""Argument and safety-bound tests for the controlled POST tester."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from load_test import run_test, validate_arguments


def arguments(**overrides):
    values = {
        "url": "http://127.0.0.1:5000/login",
        "requests": 20,
        "workers": 2,
        "duration": 15,
        "rate": 2,
        "json_progress": False,
        "connect_timeout": 2,
        "read_timeout": 5,
        "username": "maya.chen",
        "password": "NotTheDemoPassword!2026",
    }
    values.update(overrides)
    return SimpleNamespace(**values)


class LoadTesterSafetyTests(unittest.TestCase):
    def test_local_host_and_compose_targets_are_allowed(self):
        for url in (
            "http://127.0.0.1:5000/login",
            "http://127.0.0.1:5001/login",
            "http://localhost:3456/login",
            "http://localhost:3458/login",
            "http://edutrack-vulnerable:5000/login",
            "http://edutrack-secure-waf:8080/login",
            "http://edutrack-patched-waf:8080/login",
        ):
            with self.subTest(url=url):
                validate_arguments(arguments(url=url))

    def test_external_or_unexpected_target_is_rejected(self):
        for url in (
            "https://127.0.0.1:5000/login",
            "http://example.com:5000/login",
            "http://edutrack-vulnerable:5000/",
            "http://edutrack-vulnerable:8080/login",
            "http://edutrack-secure:5000/login",
        ):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    validate_arguments(arguments(url=url))

    def test_request_volume_workers_and_duration_are_bounded(self):
        invalid_values = (
            {"requests": 0},
            {"requests": 501},
            {"workers": 0},
            {"workers": 11},
            {"duration": 0},
            {"duration": 121},
        )
        for override in invalid_values:
            with self.subTest(override=override):
                with self.assertRaises(ValueError):
                    validate_arguments(arguments(**override))

    def test_run_stops_at_the_configured_request_cap(self):
        fixed_response = {"status": 302, "elapsed_ms": 1.0, "failure": None}
        with patch("load_test.record_request", return_value=fixed_response):
            summary = run_test(arguments(requests=3, workers=2))

        self.assertEqual(summary["completed"], 3)


if __name__ == "__main__":
    unittest.main()
