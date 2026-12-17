#!/usr/bin/env python3
"""Check what this machine can render, or install everything with one command.

    python3 check_setup.py                # check only (Windows: python check_setup.py)
    python3 check_setup.py --install      # install what's missing, then check again
        --no-latex   skip LaTeX (equations then use matplotlib's mathtext; most look the same)
    python3 check_setup.py --wait         # wait for a background install, then check
    python3 check_setup.py --prefetch     # start the install in the background and return
                                          # at once (the plugin runs this at session start)

--install puts Manim, the Phonon voice (Miles), the speech check (faster-whisper),
pypdf, matplotlib and a bundled ffmpeg into one environment, ~/.paper-explainer/venv
(about 900 MB with models, a few minutes). It uses
`uv` when available (it also fetches a suitable Python), else the venv module. It adds
system libraries and LaTeX only where it can do so without a password prompt (Linux as
root or with passwordless sudo); otherwise it prints the one command to run.

The last two lines are machine-readable:
    MODE=manim-latex     Manim + LaTeX: full quality (use this)
    MODE=manim-nolatex   Manim without LaTeX: paper_scene.math() falls back to
                         matplotlib mathtext; fine for most formulas
    MODE=matplotlib      No Manim: animate with matplotlib.animation instead
    MODE=installing      A background install is still running: run --wait before rendering
    VOICE=phonon:Miles | kokoro:af_heart | omnivoice:male, american accent | none
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill_env import BIN, HOME, VENV, WINDOWS, ffmpeg, find_python, venv_exe  # noqa: E402

SYSTEM = platform.system()
CORE = ["manim", "matplotlib", "pypdf", "imageio-ffmpeg"]
VOICE = ["ptts", "soundfile", "numpy"]
CHECK = ["faster-whisper"]          # speech check: CTranslate2, no torch
READY = HOME / "ready"              # written when an install finished with Manim and a voice
LOCK = HOME / "install.lock"        # present while an install runs
LOG = HOME / "install.log"
FAILED = HOME / "install.failed"    # an install ended without Manim or a voice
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
        "speech check": find_python("faster_whisper", "soundfile", env_var="PAPER_TTS_PYTHON"),
    }


def installing() -> bool:
    """True while an install is running. The lock holds the installer's process id, so a
    lock left by an install that was killed (a reboot, say) is ignored; any lock expires
    after an hour."""
    try:
        if time.time() - LOCK.stat().st_mtime >= 3600:
            return False
        pid = int(LOCK.read_text().strip())
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        return True
    if WINDOWS:                     # os.kill(pid, 0) would terminate the process on Windows
        return True
    try:
        os.kill(pid, 0)             # signal 0: only checks that the process exists
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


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
    if installing():
        mode = "installing"
        print(f"\nAn install is running in the background (log: {LOG}). Run with --wait before rendering.")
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

def run(cmd: list[str], tries: int = 1) -> bool:
    """Run a command; retry (for model downloads that hit a rate limit) with a pause."""
    for i in range(tries):
        print("  $ " + " ".join(cmd), flush=True)
        if subprocess.run(cmd).returncode == 0:
            return True
        if i + 1 < tries:
            print("  retrying in 30 s", flush=True)
            time.sleep(30)
    return False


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


def install(latex: bool) -> None:
    print(f"Installing into {VENV}\n")
    if not make_venv():
        return
    print("\n[1/4] Manim, matplotlib, pypdf, ffmpeg")
    if not pip(CORE):
        print("  Retrying after adding the system libraries Manim builds against.")
        if system_libs():
            pip(CORE)
    print("\n[2/4] Narration voice (Phonon, Miles) and speech check (faster-whisper)")
    if pip(VOICE + CHECK):
        print("  Downloading the voice and speech-check models once (about 250 MB)...")
        run([str(venv_exe(VENV)), "-c",
             "import ptts; t = ptts.TTS(lang='en'); t.synth('Ready.', voice='Miles'); print('  voice ready')"], tries=3)
        run([str(venv_exe(VENV)), "-c",
             "from faster_whisper import WhisperModel; WhisperModel('base.en', device='cpu', compute_type='int8');"
             " print('  speech check ready')"], tries=3)
    ffmpeg_shim()
    print("\n[3/4] LaTeX (exact equations)")
    if not latex:
        print("  skipped (--no-latex)")
    elif shutil.which("latex") and shutil.which("dvisvgm"):
        print("  already installed")
    elif not (SYSTEM == "Linux" and apt(LINUX_LATEX)):
        print("  Not installed (needs an admin password). Optional; to add it later run:")
        print_latex_help()
    s = status()
    print("\n[4/4] Result")
    if s["manim"] and s["voice: phonon"]:
        READY.write_text(time.strftime("%Y-%m-%d %H:%M:%S\n"))
        FAILED.unlink(missing_ok=True)
        print("  ready")
    else:
        FAILED.write_text(time.strftime("%Y-%m-%d %H:%M:%S\n"))
        print("  incomplete: see the messages above")
    print()


def locked_install(latex: bool) -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    LOCK.write_text(str(os.getpid()))
    try:
        install(latex)
    finally:
        LOCK.unlink(missing_ok=True)


def prefetch() -> None:
    """Session-start hook: begin the one-time install in the background and return at once.
    Prints one line, which Claude Code adds to the session so Claude knows the state."""
    if os.environ.get("PAPER_EXPLAINER_AUTO_SETUP", "1") == "0":
        return
    if READY.exists() and venv_exe(VENV).exists():
        return
    if installing():
        print(f"paper-explainer: video tools are still installing in the background (log: {LOG}).")
        return
    if FAILED.exists() and time.time() - FAILED.stat().st_mtime < 86400:
        print(f"paper-explainer: the background install did not finish (log: {LOG}); "
              "check_setup.py --install shows why. Not retrying automatically for 24 h.")
        return
    HOME.mkdir(parents=True, exist_ok=True)
    LOCK.write_text("starting")
    kw: dict = {"stdin": subprocess.DEVNULL, "stderr": subprocess.STDOUT, "close_fds": True}
    if WINDOWS:
        kw["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    env = {**os.environ, "PAPER_EXPLAINER_LOCK_HELD": "1"}      # the child owns this lock
    with open(LOG, "w") as log:
        child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--install"],
                                 stdout=log, env=env, **kw)
    LOCK.write_text(str(child.pid))
    print("paper-explainer: installing the video tools in the background (first session only, "
          f"a few minutes; log: {LOG}). Run check_setup.py --wait before the first render.")


def wait() -> None:
    if installing():
        print(f"Waiting for the background install (log: {LOG})...", flush=True)
        while installing():
            time.sleep(3)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--install", action="store_true", help="install what's missing")
    ap.add_argument("--no-latex", action="store_true", help="with --install: skip LaTeX")
    ap.add_argument("--whisper", action="store_true", help=argparse.SUPPRESS)  # now part of --install
    ap.add_argument("--prefetch", action="store_true", help="start the install in the background")
    ap.add_argument("--wait", action="store_true", help="wait for a background install, then check")
    a = ap.parse_args()
    if a.prefetch:
        prefetch()
        return
    if a.install:
        if not os.environ.get("PAPER_EXPLAINER_LOCK_HELD"):
            wait()                  # never run two installs into one folder at once
        locked_install(latex=not a.no_latex)
    if a.wait:
        wait()
    report(status())


if __name__ == "__main__":
    main()
