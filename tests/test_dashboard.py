"""Target selection and startup tests for the local dashboard."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import call, patch

import dashboard


class DashboardTargetTests(unittest.TestCase):
    def test_patched_target_uses_patched_waf_endpoint(self):
        target = dashboard.TARGETS["3"]

        self.assertEqual(target["service"], "edutrack-patched-waf")
        self.assertEqual(
            target["internal_url"],
            "http://edutrack-patched-waf:8080/login",
        )
        self.assertEqual(target["host_url"], "http://127.0.0.1:3458/login")

    def test_patched_target_starts_patched_profile(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            patched_app = Path(temporary_directory) / "patched-demo" / "secure" / "app.py"
            patched_app.parent.mkdir(parents=True)
            patched_app.touch()

            with (
                patch.object(dashboard, "ROOT", Path(temporary_directory)),
                patch.object(
                    dashboard,
                    "compose",
                    return_value=SimpleNamespace(returncode=0, stderr=""),
                ) as compose,
                patch.object(dashboard.console, "print"),
            ):
                dashboard.start_services(dashboard.TARGETS["3"])

        self.assertIn(
            call(
                "--profile",
                "patched",
                "up",
                "-d",
                "--build",
                "edutrack-patched-waf",
            ),
            compose.call_args_list,
        )

    def test_patched_target_requires_generated_app(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            with (
                patch.object(dashboard, "ROOT", Path(temporary_directory)),
                patch.object(dashboard, "compose") as compose,
            ):
                with self.assertRaisesRegex(RuntimeError, "Generate the patched app first"):
                    dashboard.start_services(dashboard.TARGETS["3"])

        compose.assert_not_called()


if __name__ == "__main__":
    unittest.main()
