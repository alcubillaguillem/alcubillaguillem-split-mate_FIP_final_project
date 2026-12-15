"""What `npm test` runs: pytest, as the course's checks and exercises expect.

If the dependencies are not installed (CI runs `npm test` before it sets up Python), they are
installed first into a throwaway virtual environment, `.venv-test/`, which git ignores.
pgserver (the local PostgreSQL for tests) ships for Python 3.9 to 3.12 only, so that environment
is built with a Python in that range: this one if it fits, else one found on the machine
(GitHub's runners keep several in /opt/hostedtoolcache).
"""
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUPPORTED = ("3.12", "3.11", "3.10", "3.9")


def supported_python() -> str:
    if f"{sys.version_info.major}.{sys.version_info.minor}" in SUPPORTED:
        return sys.executable
    for version in SUPPORTED:
        found = shutil.which(f"python{version}") or next(
            iter(sorted(glob.glob(f"/opt/hostedtoolcache/Python/{version}.*/x64/bin/python3"), reverse=True)), None)
        if found:
            return found
    sys.exit("No Python 3.9-3.12 found: install one, or run pytest inside the project's .venv")


try:
    import fastapi, pgserver, pytest  # noqa: F401, E401
    python = sys.executable
except ImportError:
    env = ROOT / ".venv-test"
    python = str(env / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
    if not Path(python).exists():
        subprocess.run([supported_python(), "-m", "venv", str(env)], check=True)
    subprocess.run([python, "-m", "pip", "install", "-q", "-r", str(ROOT / "requirements.txt")], check=True)

sys.exit(subprocess.call([python, "-m", "pytest", "-q", *sys.argv[1:]], cwd=ROOT))
