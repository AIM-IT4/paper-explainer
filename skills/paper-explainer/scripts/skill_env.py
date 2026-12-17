"""Where paper-explainer keeps its tools, on Linux, macOS and Windows.

`check_setup.py --install` puts everything (Manim, the Phonon voice, pypdf, matplotlib
and a bundled ffmpeg) into ONE virtual environment:

    ~/.paper-explainer/venv          ($PAPER_EXPLAINER_HOME/venv to move it)

The other scripts find it from here, so users never activate anything. Older
per-tool environments (~/.manim-venv, ~/.phonon-venv, ~/.tts-venv) still work.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

WINDOWS = os.name == "nt"
HOME = Path(os.environ.get("PAPER_EXPLAINER_HOME", Path.home() / ".paper-explainer"))
VENV = HOME / "venv"
BIN = HOME / "bin"          # holds an `ffmpeg` shim when the system has none


def venv_exe(venv: Path, name: str = "python") -> Path:
    """bin/python on Linux and macOS, Scripts\\python.exe on Windows."""
    return venv / ("Scripts" if WINDOWS else "bin") / (name + (".exe" if WINDOWS else ""))


def can_import(python: str, *modules: str) -> bool:
    return subprocess.run([python, "-c", "import " + ", ".join(modules)],
                          capture_output=True).returncode == 0


def find_python(*modules: str, env_var: str | None = None, legacy: tuple[str, ...] = ()) -> str | None:
    """First interpreter that can import all `modules`: $env_var, the skill venv,
    the legacy venvs named in `legacy` (e.g. ".phonon-venv"), then this Python."""
    cands = [os.environ.get(env_var) if env_var else None, str(venv_exe(VENV))]
    cands += [str(venv_exe(Path.home() / name)) for name in legacy]
    cands.append(sys.executable)
    seen = set()
    for c in cands:
        if not c or c in seen or not Path(c).exists():
            continue
        seen.add(c)
        if can_import(c, *modules):
            return c
    return None


def tool_env(env: dict | None = None) -> dict:
    """os.environ with the ffmpeg shim folder first on PATH."""
    env = dict(os.environ if env is None else env)
    if BIN.is_dir():
        env["PATH"] = str(BIN) + os.pathsep + env.get("PATH", "")
    return env


def ffmpeg() -> str | None:
    """ffmpeg on PATH, else the shim that --install made from imageio-ffmpeg."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    shim = BIN / ("ffmpeg.exe" if WINDOWS else "ffmpeg")
    return str(shim) if shim.exists() else None


def media_duration(path: Path) -> float:
    """Length of a video or audio file in seconds, using ffprobe when present,
    otherwise the 'Duration:' line ffmpeg prints."""
    if shutil.which("ffprobe"):
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                              "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout.strip()
        try:
            return float(out)
        except ValueError:
            pass
    exe = ffmpeg()
    if not exe:
        return 0.0
    err = subprocess.run([exe, "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", err)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
