#!/usr/bin/env python3
"""Check what this machine can render, or install everything with one command.

    python3 check_setup.py                # check only (Windows: python check_setup.py)
    python3 check_setup.py --install      # install what's missing, then check again
        --no-latex   skip LaTeX (equations then use matplotlib's mathtext; most look the same)
        --whisper    also install the Whisper check for narration (torch, ~1 GB)

--install puts Manim, the Phonon voice (Miles), pypdf, matplotlib and a bundled ffmpeg
into one environment, ~/.paper-explainer/venv (about 600 MB, a few minutes). It uses
`uv` when available (it also fetches a suitable Python), else the venv module. It adds
system libraries and LaTeX only where it can do so without a password prompt (Linux as
root or with passwordless sudo); otherwise it prints the one command to run.

The last two lines are machine-readable:
    MODE=manim-latex     Manim + LaTeX: full quality (use this)
    MODE=manim-nolatex   Manim without LaTeX: paper_scene.math() falls back to
                         matplotlib mathtext; fine for most formulas
    MODE=matplotlib      No Manim: animate with matplotlib.animation instead
    VOICE=phonon:Miles | kokoro:af_heart | omnivoice:male, american accent | none
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill_env import BIN, VENV, WINDOWS, ffmpeg, find_python, venv_exe  # noqa: E402

SYSTEM = platform.system()
CORE = ["manim", "matplotlib", "pypdf", "imageio-ffmpeg"]
VOICE = ["ptts", "soundfile", "numpy"]
WHISPER = ["transformers", "librosa"]
LINUX_LIBS = ["pkg-config", "libcairo2-dev", "libpango1.0-dev", "python3-dev", "build-essential"]
LINUX_LATEX = ["texlive-latex-base", "texlive-latex-recommended", "texlive-latex-extra",
               "texlive-fonts-recommended", "dvisvgm"]


# ---------------------------------------------------------------- checking

def find_manim() -> str | None:
    if os.environ.get("MANIM_BIN"):
        return os.environ["MANIM_BIN"]
    py = find_python("manim", env_var="PAPER_MANIM_PYTHON", legacy=(".manim-venv",))
    return f"{py} -m manim" if py else shutil.which("manim")


def status() -> dict:
    tts_py = find_python("kokoro_onnx", env_var="PAPER_TTS_PYTHON", legacy=(".tts-venv",))
    omni_py = find_python("omnivoice", env_var="PAPER_TTS_PYTHON", legacy=(".tts-venv",))
    return {
        "manim": find_manim(),
        "ffmpeg": ffmpeg(),
        "latex": shutil.which("latex"),
        "dvisvgm": shutil.which("dvisvgm"),
        "pdf text (pypdf)": shutil.which("pdftotext") or find_python("pypdf"),
        "voice: phonon": find_python("ptts", "soundfile", env_var="PAPER_PHONON_PYTHON", legacy=(".phonon-venv",)),
        "voice: kokoro": tts_py,
        "voice: omnivoice": omni_py,
    }


def report(s: dict) -> None:
    for k, v in s.items():
        print(f"{'ok ' if v else '-- '} {k:18} {v or 'missing'}")
    if s["manim"]:
        parts = s["manim"].split(" -m ")
        argv = [parts[0], "-m", "manim"] if len(parts) == 2 else [s["manim"]]
        ver = subprocess.run(argv + ["--version"], capture_output=True, text=True).stdout.strip()
        print(f"    {ver}")
    missing_core = not (s["manim"] and s["ffmpeg"] and s["voice: phonon"])
    if missing_core:
        print("\nTo install everything (one command, a few minutes):")
        print(f"  {'python' if WINDOWS else 'python3'} {Path(__file__).resolve()} --install")
    elif not (s["latex"] and s["dvisvgm"]):
        print("\nOptional: LaTeX makes equations match the paper exactly.")
        print_latex_help()
    latex = s["latex"] and s["dvisvgm"]
    mode = ("manim-latex" if latex else "manim-nolatex") if s["manim"] and s["ffmpeg"] else "matplotlib"
    voice = ("phonon:Miles" if s["voice: phonon"] else "kokoro:af_heart" if s["voice: kokoro"]
             else "omnivoice:male, american accent" if s["voice: omnivoice"] else "none")
    print(f"\nMODE={mode}\nVOICE={voice}")


def print_latex_help() -> None:
    if SYSTEM == "Linux":
        print("  sudo apt-get install -y " + " ".join(LINUX_LATEX))
    elif SYSTEM == "Darwin":
        print("  brew install --cask basictex   # then, in a new terminal:")
        print("  sudo tlmgr update --self && sudo tlmgr install standalone preview dvisvgm")
    else:
        print("  winget install MiKTeX.MiKTeX   (or https://miktex.org/download)")


# ---------------------------------------------------------------- installing

def run(cmd: list[str]) -> bool:
    print("  $ " + " ".join(cmd), flush=True)
    return subprocess.run(cmd).returncode == 0


def admin() -> list[str] | None:
    """Prefix for admin commands that won't prompt for a password, or None."""
    if WINDOWS:
        return None
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        return []
    if shutil.which("sudo") and subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode == 0:
        return ["sudo", "-n"]
    return None


def apt(pkgs: list[str]) -> bool:
    pre = admin()
    if pre is None or not shutil.which("apt-get"):
        return False
    env = ["env", "DEBIAN_FRONTEND=noninteractive"]
    return run(pre + env + ["apt-get", "install", "-y", "-q", *pkgs]) or \
        (run(pre + ["apt-get", "update", "-q"]) and run(pre + env + ["apt-get", "install", "-y", "-q", *pkgs]))


def make_venv() -> bool:
    if venv_exe(VENV).exists():
        return True
    VENV.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("uv") and run(["uv", "venv", "--python", ">=3.10,<3.14", str(VENV)]):
        return True
    if sys.version_info < (3, 10):
        print("  Needs Python 3.10 or newer: install it from python.org, or install uv "
              "(https://docs.astral.sh/uv/) and run this again.")
        return False
    if run([sys.executable, "-m", "venv", str(VENV)]):
        return True
    if SYSTEM == "Linux" and apt(["python3-venv"]):     # Debian/Ubuntu ship venv separately
        shutil.rmtree(VENV, ignore_errors=True)
        return run([sys.executable, "-m", "venv", str(VENV)])
    print("  Could not create a virtual environment. On Debian/Ubuntu: sudo apt-get install python3-venv")
    return False


def pip(pkgs: list[str], index: str | None = None) -> bool:
    py = str(venv_exe(VENV))
    extra = ["--index-url", index] if index else []
    if shutil.which("uv"):
        return run(["uv", "pip", "install", "--python", py, *extra, *pkgs])
    return run([py, "-m", "pip", "install", "--disable-pip-version-check", "-q", *extra, *pkgs])


def system_libs() -> bool:
    """Cairo and Pango headers, needed where pycairo has no prebuilt wheel."""
    if SYSTEM == "Linux":
        if apt(LINUX_LIBS):
            return True
        print("  Manim needs Cairo and Pango. Run ONE of these, then --install again:")
        print("    sudo apt-get install -y " + " ".join(LINUX_LIBS))
        print("    sudo dnf install -y cairo-devel pango-devel python3-devel pkgconf gcc")
        print("    sudo pacman -S --needed cairo pango pkgconf base-devel")
        return False
    if SYSTEM == "Darwin":
        if shutil.which("brew"):
            return run(["brew", "install", "cairo", "pango", "pkg-config"])
        print("  Install Homebrew (https://brew.sh), then: brew install cairo pango pkg-config")
    return False


def ffmpeg_shim() -> None:
    """Expose the ffmpeg that ships inside imageio-ffmpeg as plain `ffmpeg`."""
    if ffmpeg():
        return
    out = subprocess.run([str(venv_exe(VENV)), "-c", "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"],
                         capture_output=True, text=True).stdout.strip()
    if not out:
        return
    BIN.mkdir(parents=True, exist_ok=True)
    shim = BIN / ("ffmpeg.exe" if WINDOWS else "ffmpeg")
    shim.unlink(missing_ok=True)
    try:
        shim.symlink_to(out)
    except OSError:                                     # Windows without symlink rights
        shutil.copy2(out, shim)
    print(f"  ffmpeg -> {shim}")


def install(latex: bool, whisper: bool) -> None:
    print(f"Installing into {VENV}\n")
    if not make_venv():
        return
    print("\n[1/4] Manim, matplotlib, pypdf, ffmpeg")
    if not pip(CORE):
        print("  Retrying after adding the system libraries Manim builds against.")
        if system_libs():
            pip(CORE)
    print("\n[2/4] Narration voice (Phonon, Miles)")
    if pip(VOICE):
        print("  Downloading the voice model once (about 100 MB)...")
        run([str(venv_exe(VENV)), "-c",
             "import ptts; t = ptts.TTS(lang='en'); t.synth('Ready.', voice='Miles'); print('  voice ready')"])
    ffmpeg_shim()
    print("\n[3/4] LaTeX (exact equations)")
    if not latex:
        print("  skipped (--no-latex)")
    elif shutil.which("latex") and shutil.which("dvisvgm"):
        print("  already installed")
    elif not (SYSTEM == "Linux" and apt(LINUX_LATEX)):
        print("  Not installed (needs an admin password). Optional; to add it later run:")
        print_latex_help()
    print("\n[4/4] Whisper narration check")
    if whisper:
        pip(["torch"], index="https://download.pytorch.org/whl/cpu") and pip(WHISPER)
    else:
        print("  skipped (add --whisper to install; optional QA, ~1 GB)")
    print()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--install", action="store_true", help="install what's missing")
    ap.add_argument("--no-latex", action="store_true", help="with --install: skip LaTeX")
    ap.add_argument("--whisper", action="store_true", help="with --install: add the Whisper check")
    a = ap.parse_args()
    if a.install:
        install(latex=not a.no_latex, whisper=a.whisper)
    report(status())


if __name__ == "__main__":
    main()
