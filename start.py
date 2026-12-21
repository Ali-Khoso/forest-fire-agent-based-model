"""One-click start: prepares a private Python environment, then opens the simulator."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def installed_python():
    if sys.version_info >= (3, 12):
        return sys.executable
    for version in ("3.14", "3.13", "3.12"):
        for found in (shutil.which(f"python{version}"), f"/opt/homebrew/bin/python{version}",
                      f"/usr/local/bin/python{version}",
                      f"/Library/Frameworks/Python.framework/Versions/{version}/bin/python3"):
            if found and Path(found).exists():
                return found
    return None


def make_environment():
    python = installed_python()
    if python:
        subprocess.check_call([python, "-m", "venv", str(ROOT / ".venv")])
        return
    # No Python 3.12+ here: use uv to fetch a private copy that stays inside this folder
    print("Downloading a private Python 3.12 into this project folder...", flush=True)
    tools = ROOT / ".tools"
    tools_bin = tools / ("Scripts" if os.name == "nt" else "bin")
    subprocess.check_call([sys.executable, "-m", "venv", str(tools)])
    subprocess.check_call([str(tools_bin / "python"), "-m", "pip", "install", "-q", "uv"])
    env = dict(os.environ, UV_PYTHON_INSTALL_DIR=str(ROOT / ".python"),
               UV_CACHE_DIR=str(tools / "cache"))
    subprocess.check_call([str(tools_bin / "uv"), "venv", "--clear", "--seed", "--python", "3.12",
                           "--python-preference", "only-managed", str(ROOT / ".venv")], env=env)


if not PY.exists():
    print("First run: creating the environment (a few minutes, needs internet)...", flush=True)
    make_environment()
if subprocess.call([str(PY), "-c", "import mesa, numpy, pandas, matplotlib, PIL"],
                   stderr=subprocess.DEVNULL):
    print("Installing packages...", flush=True)
    subprocess.check_call([str(PY), "-m", "pip", "install", "-q", "-r", str(ROOT / "requirements.txt")])
sys.exit(subprocess.call([str(PY), str(ROOT / "webui" / "server.py"), *sys.argv[1:]]))
