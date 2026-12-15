"""What `npm test` runs: pytest, as the course's checks and exercises expect.

If the dependencies are not installed (CI runs `npm test` before it sets up Python), they are
installed first into a throwaway virtual environment, `.venv-test/`, which git ignores.
"""
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:
    import fastapi, pgserver, pytest  # noqa: F401, E401
    python = sys.executable
except ImportError:
    env = ROOT / ".venv-test"
    if not env.exists():
        venv.create(env, with_pip=True)
    python = str(env / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
    subprocess.run([python, "-m", "pip", "install", "-q", "-r", str(ROOT / "requirements.txt")], check=True)

sys.exit(subprocess.call([python, "-m", "pytest", "-q", *sys.argv[1:]], cwd=ROOT))
