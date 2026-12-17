"""Tests for generating the isolated patched EduTrack demo app."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class SecurityPatchScriptTests(unittest.TestCase):
    def test_script_patches_a_fresh_copy_without_copying_the_database(self):
        repository_root = Path(__file__).resolve().parents[1]
        script_path = repository_root / "scripts" / "apply-security-patches.py"
        secure_root = repository_root / "secure"
        vulnerable_app = repository_root / "vulnerable" / "app.py"
        vulnerable_app_before = vulnerable_app.read_bytes()

        with tempfile.TemporaryDirectory() as temporary_directory:
            output_root = Path(temporary_directory) / "patched-demo"
            subprocess.run(
                [
                    sys.executable,
                    str(script_path),
                    "--output",
                    str(output_root),
                ],
                cwd=repository_root,
                check=True,
                capture_output=True,
                text=True,
            )

            for relative_path in (
                "app.py",
                "database.py",
                "requirements.txt",
                "Dockerfile",
                "static/css/style.css",
                "templates/announcements.html",
                "templates/error.html",
            ):
                with self.subTest(file=relative_path):
                    self.assertEqual(
                        (output_root / "secure" / relative_path).read_bytes(),
                        (secure_root / relative_path).read_bytes(),
                    )

            self.assertTrue((output_root / "secure" / "__init__.py").is_file())
            self.assertFalse(
                (output_root / "secure" / "database" / "edutrack.db").exists()
            )
            self.assertEqual(vulnerable_app.read_bytes(), vulnerable_app_before)


if __name__ == "__main__":
    unittest.main()
