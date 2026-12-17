"""Apply the secure-app changes to an isolated copy of the vulnerable app."""

import argparse
import difflib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


PATCHED_FILES = (
    "app.py",
    "database.py",
    "requirements.txt",
    "Dockerfile",
    "static/css/style.css",
    "templates/announcements.html",
    "templates/error.html",
)


def build_patch(vulnerable_root, secure_root):
    patch_lines = []
    for relative_path in PATCHED_FILES:
        before_path = vulnerable_root / relative_path
        after_path = secure_root / relative_path
        if not before_path.is_file() or not after_path.is_file():
            raise FileNotFoundError(
                f"Cannot create patch; matching files are required: {relative_path}"
            )

        before_lines = before_path.read_text(encoding="utf-8").splitlines(
            keepends=True
        )
        after_lines = after_path.read_text(encoding="utf-8").splitlines(
            keepends=True
        )
        normalized_path = relative_path.replace("\\", "/")
        patch_lines.extend(
            difflib.unified_diff(
                before_lines,
                after_lines,
                fromfile=f"a/secure/{normalized_path}",
                tofile=f"b/secure/{normalized_path}",
                n=3,
            )
        )

    return "".join(patch_lines)


def main():
    parser = argparse.ArgumentParser(
        description="Patch a separate copy of the vulnerable app using the secure implementation."
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output directory (default: patched-demo in the repository root)",
    )
    arguments = parser.parse_args()

    repository_root = Path(__file__).resolve().parent.parent
    vulnerable_root = repository_root / "vulnerable"
    secure_root = repository_root / "secure"
    output_root = (arguments.output or repository_root / "patched-demo").resolve()
    patched_package = output_root / "secure"

    if not vulnerable_root.is_dir() or not secure_root.is_dir():
        parser.error("Run this script from a complete EduTrack repository.")
    if output_root.exists():
        parser.error(f"Output path already exists: {output_root}")
    if output_root == repository_root:
        parser.error("Output path must not replace the repository.")
    if any(
        source_root == output_root or source_root in output_root.parents
        for source_root in (vulnerable_root, secure_root)
    ):
        parser.error("Output path must not be inside either source app.")

    output_root.mkdir(parents=True)
    try:
        shutil.copytree(
            vulnerable_root,
            patched_package,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.db"),
        )
        shutil.copy2(secure_root / "__init__.py", patched_package / "__init__.py")

        patch = build_patch(vulnerable_root, secure_root)
        if not patch:
            raise RuntimeError("No security changes were found between the app versions.")

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".patch",
            delete=False,
        ) as patch_file:
            patch_file.write(patch)
            patch_path = Path(patch_file.name)

        try:
            subprocess.run(
                ["git", "apply", "--check", str(patch_path)],
                cwd=output_root,
                check=True,
            )
            subprocess.run(
                ["git", "apply", str(patch_path)],
                cwd=output_root,
                check=True,
            )
        finally:
            patch_path.unlink(missing_ok=True)
    except Exception:
        shutil.rmtree(output_root)
        raise

    print(f"Applied the secure-app changes to: {patched_package}")
    print("A fresh database will be initialized on first start; no demo database was copied.")
    print("Run from the output folder with: python -m secure.app")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Could not apply security patches: {error}", file=sys.stderr)
        sys.exit(1)
