"""Set up and start My Plant Sanctuary on Mac, Windows or Linux.

Run it from any folder:  python3 scripts/start.py   (Windows: py scripts\\start.py)
"""

import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
REQUIREMENTS = ROOT / "backend" / "requirements.txt"
INSTALLED = VENV / "installed-requirements.txt"
ADDRESS = "http://localhost:8000"


def run(*command):
    subprocess.run([str(part) for part in command], cwd=str(ROOT), check=True)


def is_running():
    try:
        with urllib.request.urlopen(ADDRESS + "/api/health", timeout=1) as response:
            return response.status == 200
    except (OSError, urllib.error.URLError):
        return False


def open_when_ready():
    for _ in range(60):
        if is_running():
            webbrowser.open(ADDRESS)
            return
        time.sleep(0.5)


def main():
    if sys.version_info < (3, 11):
        sys.exit("Python 3.11 or newer is needed. Get it from https://www.python.org/downloads/")
    if is_running():
        webbrowser.open(ADDRESS)
        sys.exit("The app is already running at " + ADDRESS)

    if not PYTHON.exists():
        print("Creating a private Python folder...")
        run(sys.executable, "-m", "venv", VENV)
    wanted = REQUIREMENTS.read_text(encoding="utf-8")
    if not INSTALLED.exists() or INSTALLED.read_text(encoding="utf-8") != wanted:
        print("Installing what the app needs (first run only)...")
        run(PYTHON, "-m", "pip", "install", "--quiet", "-r", REQUIREMENTS)
        INSTALLED.write_text(wanted, encoding="utf-8")

    if not (ROOT / "frontend" / "dist" / "index.html").exists():
        npm = shutil.which("npm")
        if npm is None:
            sys.exit("The screens are not built yet. Install Node.js from https://nodejs.org/ and rerun.")
        run(npm, "--prefix", ROOT / "frontend", "ci")
        run(npm, "--prefix", ROOT / "frontend", "run", "build")

    run(PYTHON, "-m", "backend.seed")
    threading.Thread(target=open_when_ready, daemon=True).start()
    print("Starting at " + ADDRESS + ". Press Ctrl+C to stop.")
    # The app itself turns away devices without the PIN, and everyone until a PIN is set.
    network = ("--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers")
    run(PYTHON, "-m", "uvicorn", "backend.main:app", *network)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
    except subprocess.CalledProcessError as problem:
        sys.exit("This step failed: " + " ".join(problem.cmd))
