"""Fast checks for the skill. They need only Python and pytest, no Manim or voice install."""
from __future__ import annotations

import importlib
import io
import json
import os
import py_compile
import re
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "paper-explainer"
sys.path[:0] = [str(SKILL / "scripts"), str(SKILL / "assets")]

import check_setup  # noqa: E402
import fetch_paper  # noqa: E402
import palette  # noqa: E402
import skill_env  # noqa: E402


def _skill_files() -> dict[str, bytes]:
    return {p.relative_to(SKILL).as_posix(): p.read_bytes() for p in sorted(SKILL.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}


# ---------------------------------------------------------------- manifests

def test_plugin_and_marketplace_agree():
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    entry = next(p for p in market["plugins"] if p["name"] == plugin["name"])
    assert plugin["name"] == "paper-explainer"
    assert entry["source"] == "./"
    assert entry.get("version", plugin["version"]) == plugin["version"]
    assert (ROOT / plugin["icon"]).is_file()


def test_skill_frontmatter():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert m, "SKILL.md must start with YAML frontmatter"
    meta = dict(line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line)
    assert meta["name"] == "paper-explainer"
    assert 50 < len(meta["description"]) <= 1024
    assert len(text.splitlines()) < 500, "keep SKILL.md short; move detail to references/"


def test_packaged_skill_matches_source():
    """paper-explainer.skill (for the Claude app) must be rebuilt after every skill change."""
    with zipfile.ZipFile(ROOT / "paper-explainer.skill") as z:
        packed = {n.removeprefix("paper-explainer/"): z.read(n) for n in z.namelist() if not n.endswith("/")}
    source = _skill_files()
    assert sorted(packed) == sorted(source), "file list differs: rebuild paper-explainer.skill"
    stale = [n for n in source if packed[n] != source[n]]
    assert not stale, f"stale in paper-explainer.skill: {stale}; rebuild it (see CONTRIBUTING.md)"


@pytest.mark.parametrize("path", sorted(str(p.relative_to(ROOT)) for p in
                                        [*SKILL.rglob("*.py"), *(ROOT / "demos").rglob("*.py")]))
def test_python_compiles(path):
    py_compile.compile(str(ROOT / path), doraise=True, cfile=None)


# ---------------------------------------------------------------- palette

@pytest.mark.parametrize("theme", ["light", "dark"])
def test_palette_is_readable(theme):
    colours = palette.THEMES[theme]
    for name, hexcode in colours.items():
        if name != "BG":
            assert palette.contrast(hexcode, colours["BG"]) >= 4.5, f"{theme} {name} fails WCAG AA"


def test_theme_follows_env(monkeypatch):
    monkeypatch.setenv("PAPER_THEME", "dark")
    try:
        assert importlib.reload(palette).BG == palette.THEMES["dark"]["BG"]
    finally:
        monkeypatch.delenv("PAPER_THEME")
        importlib.reload(palette)


# ---------------------------------------------------------------- environment

@pytest.mark.parametrize("windows, expected", [(False, "bin/python"), (True, "Scripts/python.exe")])
def test_venv_python_path(monkeypatch, windows, expected):
    monkeypatch.setattr(skill_env, "WINDOWS", windows)
    assert skill_env.venv_exe(Path("venv")).as_posix() == "venv/" + expected


# ---------------------------------------------------------------- automatic setup

def test_session_start_hook_runs_prefetch():
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text())["hooks"]
    commands = [h["command"] for entry in hooks["SessionStart"] for h in entry["hooks"]]
    assert commands
    for cmd in commands:
        assert "--prefetch" in cmd
        for path in re.findall(r'"\$\{CLAUDE_PLUGIN_ROOT\}/([^"]+)"', cmd):
            assert (ROOT / path).is_file(), path


@pytest.fixture
def setup_home(tmp_path, monkeypatch):
    """check_setup with its state files in tmp_path and Popen recorded, not run."""
    for name in ("READY", "LOCK", "LOG", "FAILED"):
        monkeypatch.setattr(check_setup, name, tmp_path / getattr(check_setup, name).name)
    monkeypatch.setattr(check_setup, "HOME", tmp_path)
    monkeypatch.setattr(check_setup, "VENV", tmp_path / "venv")
    monkeypatch.delenv("PAPER_EXPLAINER_AUTO_SETUP", raising=False)
    started = []

    class FakeChild:
        pid = os.getpid()           # a process that is certainly alive

        def __init__(self, cmd, **kw):
            started.append((cmd, kw))

    monkeypatch.setattr(check_setup.subprocess, "Popen", FakeChild)
    return tmp_path, started


def test_prefetch_starts_one_background_install(setup_home, capsys):
    home, started = setup_home
    check_setup.prefetch()
    assert len(started) == 1
    cmd, kw = started[0]
    assert cmd[-1] == "--install" and kw["env"]["PAPER_EXPLAINER_LOCK_HELD"] == "1"
    assert check_setup.installing()
    assert "installing the video tools" in capsys.readouterr().out
    check_setup.prefetch()                      # the next session sees the running install
    assert len(started) == 1
    assert "still installing" in capsys.readouterr().out


def test_prefetch_is_silent_once_ready(setup_home, capsys):
    home, started = setup_home
    exe = check_setup.venv_exe(check_setup.VENV)
    exe.parent.mkdir(parents=True)
    exe.touch()
    check_setup.READY.touch()
    check_setup.prefetch()
    assert not started and capsys.readouterr().out == ""


def test_prefetch_can_be_turned_off(setup_home, monkeypatch, capsys):
    home, started = setup_home
    monkeypatch.setenv("PAPER_EXPLAINER_AUTO_SETUP", "0")
    check_setup.prefetch()
    assert not started and capsys.readouterr().out == ""


def test_prefetch_waits_a_day_after_a_failed_install(setup_home, capsys):
    home, started = setup_home
    check_setup.FAILED.touch()
    check_setup.prefetch()
    assert not started and "did not finish" in capsys.readouterr().out
    day_old = check_setup.time.time() - 90000
    os.utime(check_setup.FAILED, (day_old, day_old))
    check_setup.prefetch()
    assert len(started) == 1


@pytest.mark.skipif(os.name == "nt", reason="Windows relies on the one-hour expiry")
def test_lock_of_a_dead_installer_is_ignored(tmp_path, monkeypatch):
    import subprocess
    monkeypatch.setattr(check_setup, "LOCK", tmp_path / "install.lock")
    done = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"],
                          capture_output=True, text=True)
    check_setup.LOCK.write_text(done.stdout.strip())     # that process has exited
    assert not check_setup.installing()
    check_setup.LOCK.write_text(str(os.getpid()))
    assert check_setup.installing()


def test_stale_lock_expires(setup_home):
    check_setup.LOCK.touch()
    assert check_setup.installing()
    hour_old = check_setup.time.time() - 4000
    os.utime(check_setup.LOCK, (hour_old, hour_old))
    assert not check_setup.installing()


# ---------------------------------------------------------------- fetch_paper

def test_slugify():
    assert fetch_paper.slugify("Attention Is All You Need!") == "attention-is-all-you-need"
    assert fetch_paper.slugify("???") == "paper"


def test_strip_comments_keeps_escaped_percent():
    assert fetch_paper.strip_comments(r"50\% of $x$ % a comment") == r"50\% of $x$ "


def test_equations_are_numbered_like_latex():
    tex = r"""
\begin{equation}a = b \label{eq:one}\end{equation}
% \begin{equation}commented = out\end{equation}
\begin{equation*}c = d\end{equation*}
\[ e = f \]
\begin{align}g &= h\end{align}
"""
    out = fetch_paper.equations(tex)
    assert "## E1 (#1, equation" in out and "labels: eq:one" in out
    assert "commented" not in out
    assert "## E2 (unnumbered, equation*" in out
    assert "## E3 (unnumbered, display" in out
    assert "## E4 (#2, align" in out


def test_outline_lists_sections():
    out = fetch_paper.outline("\\section{Intro}\n\\subsection{Setup}\n% \\section{Old}\n")
    assert "- Intro  (line 1)" in out and "  - Setup  (line 2)" in out and "Old" not in out


def test_inline_inputs(tmp_path):
    (tmp_path / "main.tex").write_text("A\n\\input{sec/intro}\nB\n")
    (tmp_path / "sec").mkdir()
    (tmp_path / "sec" / "intro.tex").write_text("INTRO\n")
    text = fetch_paper.inline_inputs(tmp_path / "main.tex", tmp_path)
    assert text.index("A") < text.index("INTRO") < text.index("B")


def test_find_main_tex(tmp_path):
    (tmp_path / "macros.tex").write_text("\\newcommand{\\x}{y}")
    (tmp_path / "ms.tex").write_text("\\documentclass{article}\\begin{document}hi\\end{document}")
    assert fetch_paper.find_main_tex(tmp_path).name == "ms.tex"


def test_safe_extract_blocks_path_traversal(tmp_path):
    dest = tmp_path / "src"
    dest.mkdir()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for name in ("paper.tex", "../evil.txt", "../src2/evil.txt"):
            info = tarfile.TarInfo(name)
            info.size = 2
            tar.addfile(info, io.BytesIO(b"hi"))
        link = tarfile.TarInfo("link")
        link.type, link.linkname = tarfile.SYMTYPE, "/etc/passwd"
        tar.addfile(link)
    buf.seek(0)
    with tarfile.open(fileobj=buf) as tar:
        fetch_paper.safe_extract(tar, dest)
    assert (dest / "paper.tex").read_bytes() == b"hi"
    assert not (tmp_path / "evil.txt").exists()
    assert not (tmp_path / "src2").exists()
    assert not (dest / "link").exists()


# ---------------------------------------------------------------- demos

DEMOS = sorted(p for p in (ROOT / "demos").iterdir() if p.is_dir())


@pytest.mark.parametrize("demo", DEMOS, ids=lambda p: p.name)
def test_demo_folder(demo):
    files = {p.name: p for p in demo.iterdir()}
    assert "README.md" in files and "preview.gif" in files
    assert files["preview.gif"].stat().st_size < 500_000, "keep preview.gif under 500 kB"
    videos = [p for p in files.values() if p.suffix == ".mp4"]
    assert len(videos) == 1 and videos[0].stat().st_size < 10_000_000
    scenes = [p for p in files.values() if p.suffix == ".py"]
    assert scenes and all("(PaperScene)" in p.read_text(encoding="utf-8") for p in scenes)
    assert f"({demo.name}/)" in (ROOT / "demos" / "README.md").read_text(encoding="utf-8")
