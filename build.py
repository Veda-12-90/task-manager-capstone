"""Build script: run all tests, then package the Flask app into dist/task-manager.zip.

Usage (from the project root, with the test dependencies installed):
    python build.py
"""
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST_DIR = ROOT / "dist"
ZIP_PATH = DIST_DIR / "task-manager.zip"
ARCHIVE_ROOT = "task-manager"

# Allowlist of runtime files; tests, venvs, databases and Git files are never listed.
FILES = [
    "app.py",
    "database.py",
    "models.py",
    "routes.py",
    "services.py",
    "requirements.txt",
    "README.md",
]
DIRS = ["static"]

FORBIDDEN_PARTS = {"venv", ".git", "__pycache__", ".pytest_cache", "tests", "dist"}
FORBIDDEN_SUFFIXES = (".db", ".sqlite", ".sqlite3", ".pyc", ".pyo")
FORBIDDEN_NAMES = {".gitignore", ".gitattributes", "conftest.py"}


def run_tests():
    print(f"Running tests with Python {sys.version.split()[0]}...")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q"], cwd=ROOT
    )
    if result.returncode != 0:
        sys.exit("Build aborted: tests failed.")


def is_excluded(path: Path) -> bool:
    return (
        bool(FORBIDDEN_PARTS.intersection(path.parts))
        or path.suffix in FORBIDDEN_SUFFIXES
        or path.name in FORBIDDEN_NAMES
    )


def collect_files():
    files = [ROOT / name for name in FILES]
    for directory in DIRS:
        files.extend(p for p in (ROOT / directory).rglob("*") if p.is_file())
    files = [p for p in files if not is_excluded(p.relative_to(ROOT))]
    missing = [p for p in files if not p.exists()]
    if missing:
        sys.exit(f"Build aborted: missing files: {', '.join(map(str, missing))}")
    return sorted(files)


def package():
    DIST_DIR.mkdir(exist_ok=True)
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in collect_files():
            arcname = f"{ARCHIVE_ROOT}/{path.relative_to(ROOT).as_posix()}"
            archive.write(path, arcname)
    print(f"\nCreated {ZIP_PATH.relative_to(ROOT)}:")
    with zipfile.ZipFile(ZIP_PATH) as archive:
        for info in archive.infolist():
            print(f"  {info.filename} ({info.file_size} bytes)")


if __name__ == "__main__":
    run_tests()
    package()
    print("\nBuild succeeded.")
