#!/usr/bin/env python3
"""Render Manim scenes, collect the videos and make QA contact sheets.

Usage:
    render.py SCENE_FILE [SceneA SceneB ...] [--quality l|m|h] [--out DIR] [--gif] [--voice VOICE]
              [--theme light|dark]
    render.py --concat OUT.mp4 VIDEO1.mp4 VIDEO2.mp4 ...

  SCENE_FILE    a .py file with one or more Scene classes (all are rendered if none named)
  --quality     m = 720p30 (default: render once at the quality you send), l = 480p15,
                h = 1080p60, k = 2160p60. Manim's cache is on, so a re-render after a
                fix only redraws the animations that changed.
  --out         where the final videos go (default: ./renders next to the scene file)
  --gif         also write a GIF (good for chat apps that don't play mp4)
  --voice       narration voice: phonon:Miles (default when installed), another
                phonon voice (phonon:Harper ...), kokoro:af_heart,
                omnivoice:"male, american accent", or none.
                See scripts/tts.py for voices and licences. With a voice, a quick
                first pass collects every line the scene will say, scripts/tts.py
                synthesises the missing ones (cached by text), then the real render
                plays them in sync with the captions. While Manim renders, the
                speech check (tts.py check) transcribes any new lines; mismatches
                appear as "speech_flags" in the JSON.
  --no-check    skip the speech check
  --theme       light (default) or dark background; sets $PAPER_THEME for paper_scene.py
  --concat      stitch finished videos into one film, in the order given

For every video it writes NAME-qa.png: 6 frames in a 3x2 grid, evenly spaced
in time (last frame bottom-right). Look at it before sending: overlapping or
cut-off text, unreadable sizes and wrong numbers show up there. Scenes built
on PaperScene also report "layout_warnings" (content off-frame or under the
caption) in the JSON summary; fix them and re-render.

The folder holding paper_scene.py (../assets) is added to PYTHONPATH, so scene
files can `from paper_scene import *`. Manim is found via $MANIM_BIN, then in the
environment check_setup.py --install made (~/.paper-explainer/venv), then on PATH.
Works on Linux, macOS and Windows; ffmpeg may be the copy bundled by --install.

Prints a JSON summary on success. On a failed render it prints the tail of
Manim's traceback and exits 1.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill_env import ffmpeg, find_python, media_duration, tool_env  # noqa: E402

ASSETS = Path(__file__).resolve().parent.parent / "assets"
QUALITY_DIR = {"l": "480p15", "m": "720p30", "h": "1080p60", "k": "2160p60"}


TTS_SCRIPT = Path(__file__).resolve().parent / "tts.py"
TTS_CACHE = Path(os.environ.get("PAPER_EXPLAINER_CACHE", Path.home() / ".cache/paper-explainer")) / "tts"


def find_tts_python(voice: str) -> str | None:
    """Interpreter that has the engine for `voice` (phonon:..., kokoro:..., omnivoice:...)."""
    backend = voice.partition(":")[0]
    if backend == "phonon":
        return find_python("ptts", "soundfile", env_var="PAPER_PHONON_PYTHON", legacy=(".phonon-venv",))
    module = {"kokoro": "kokoro_onnx", "omnivoice": "omnivoice"}.get(backend)
    return find_python(module, "soundfile", env_var="PAPER_TTS_PYTHON", legacy=(".tts-venv",)) if module else None


def default_voice() -> str:
    if os.environ.get("PAPER_EXPLAINER_VOICE"):
        return os.environ["PAPER_EXPLAINER_VOICE"]
    for voice in ("phonon:Miles", "kokoro:af_heart"):
        if find_tts_python(voice):
            return voice
    return "none"


def audio_level(video: Path) -> float | None:
    """Mean volume in dB, or None when the video has no audio track."""
    r = subprocess.run([FFMPEG, "-i", str(video), "-af", "volumedetect", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "mean_volume:" in line:
            return float(line.split("mean_volume:")[1].split()[0])
    return None


def find_manim() -> list[str]:
    if os.environ.get("MANIM_BIN"):
        return [os.environ["MANIM_BIN"]]
    py = find_python("manim", env_var="PAPER_MANIM_PYTHON", legacy=(".manim-venv",))
    if py:
        return [py, "-m", "manim"]
    if shutil.which("manim"):
        return [shutil.which("manim")]
    sys.exit("Manim not found. Run: python3 scripts/check_setup.py --install")


FFMPEG = ffmpeg() or "ffmpeg"
probe_duration = media_duration


def qa_sheet(video: Path, duration: float) -> Path:
    sheet = video.with_name(video.stem + "-qa.png")
    n = 6
    fps = n / max(duration, 0.5)
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", str(video),
         "-vf", f"fps={fps:.5f}:start_time=0,scale=640:-1,tile=3x2:padding=6:color=gray",
         "-frames:v", "1", "-update", "1", str(sheet)],
        check=False,
    )
    return sheet


def to_gif(video: Path) -> Path:
    gif = video.with_suffix(".gif")
    vf = "fps=12,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(video), "-vf", vf, str(gif)], check=False)
    return gif


def concat(out: Path, videos: list[Path]) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        for v in videos:
            f.write(f"file '{v.resolve()}'\n")
        lst = f.name
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst]
    if subprocess.run(cmd + ["-c", "copy", str(out)]).returncode != 0:  # mixed formats: re-encode
        subprocess.run(cmd + ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", str(out)], check=True)
    print(json.dumps({"film": str(out), "duration_s": round(probe_duration(out), 1), "parts": len(videos)}))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scene_file", nargs="?")
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--quality", "-q", default="m", choices=list(QUALITY_DIR))
    ap.add_argument("--out")
    ap.add_argument("--gif", action="store_true")
    ap.add_argument("--concat", metavar="OUT.mp4")
    ap.add_argument("--voice", default=None, help="narration voice, or none")
    ap.add_argument("--speed", type=float, default=1.0, help="speaking speed factor")
    ap.add_argument("--no-check", action="store_true", help="skip the speech check")
    ap.add_argument("--theme", choices=["light", "dark"], default=os.environ.get("PAPER_THEME", "light"))
    a = ap.parse_args()

    if a.concat:
        vids = [Path(p) for p in ([a.scene_file] if a.scene_file else []) + a.scenes]
        concat(Path(a.concat), vids)
        return
    if not a.scene_file:
        ap.error("SCENE_FILE is required")

    src = Path(a.scene_file).resolve()
    out = Path(a.out).resolve() if a.out else src.parent / "renders"
    media = out / ".media"
    out.mkdir(parents=True, exist_ok=True)

    env = tool_env()
    env["PAPER_THEME"] = a.theme
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(ASSETS), str(src.parent), env.get("PYTHONPATH")]))
    targets = a.scenes if a.scenes else ["-a"]
    voice = a.voice or default_voice()
    checker, check_json = None, media / "speech_check.json"
    if voice.lower() != "none":
        tts_py = find_tts_python(voice)
        if not tts_py:
            sys.exit(f"No engine for voice '{voice}'. Run: python3 scripts/check_setup.py --install "
                     "(or pass --voice none for a silent video).")
        lines = media / "narration.jsonl"
        lines.parent.mkdir(parents=True, exist_ok=True)
        lines.unlink(missing_ok=True)
        env.update(PAPER_SCENE_VOICE=voice, PAPER_SCENE_TTS_CACHE=str(TTS_CACHE))
        # pass 1: run the scenes without animating (-s) just to record what will be said
        collect = find_manim() + ["-ql", "-s", "--disable_caching", "--media_dir", str(media / "collect"), str(src)] + targets
        p1 = subprocess.run(collect, env={**env, "PAPER_SCENE_COLLECT": str(lines)}, capture_output=True, text=True, cwd=src.parent)
        if p1.returncode != 0:
            print("SCRIPT PASS FAILED. Last lines of Manim output:\n" + "\n".join((p1.stdout + p1.stderr).splitlines()[-45:]))
            sys.exit(1)
        if lines.exists():
            tts = subprocess.run([tts_py, str(TTS_SCRIPT), "synth", "--lines", str(lines), "--voice", voice,
                                  "--cache", str(TTS_CACHE), "--speed", str(a.speed)], text=True,
                                 stdout=subprocess.PIPE)
            if tts.returncode != 0:
                sys.exit("Speech synthesis failed (see messages above). Re-run with --voice none to render silently.")
            check_py = None if a.no_check else find_python("faster_whisper", "soundfile", env_var="PAPER_TTS_PYTHON")
            if check_py:            # transcribe new lines while Manim renders
                check_json.unlink(missing_ok=True)
                check_log = open(media / "speech_check.log", "w")     # a file, so a full pipe never stalls it
                checker = subprocess.Popen([check_py, str(TTS_SCRIPT), "check", "--lines", str(lines),
                                            "--cache", str(TTS_CACHE), "--json", str(check_json), "--quiet"],
                                           stdout=subprocess.DEVNULL, stderr=check_log)
    else:
        env["PAPER_SCENE_VOICE"] = ""

    cmd = find_manim() + [f"-q{a.quality}", "--media_dir", str(media), str(src)] + targets
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=src.parent)
    if proc.returncode != 0:
        log = (proc.stdout + proc.stderr).splitlines()
        print("RENDER FAILED. Last lines of Manim output:\n" + "\n".join(log[-45:]))
        sys.exit(1)

    speech = None
    if checker:
        try:
            checker.wait(timeout=600)
            if checker.returncode == 0 and check_json.exists():
                speech = json.loads(check_json.read_text(encoding="utf-8"))
            else:
                tail = (media / "speech_check.log").read_text(errors="replace").strip().splitlines()
                speech = {"error": tail[-1] if tail else "speech check failed"}
        except subprocess.TimeoutExpired:
            checker.kill()
            speech = {"error": "speech check timed out"}
        finally:
            check_log.close()

    log_lines = (proc.stdout + proc.stderr).splitlines()
    layout = [l[len("LAYOUT: "):] for l in log_lines if l.startswith("LAYOUT: ")]
    missing_voice = [l[len("VOICE: "):] for l in log_lines if l.startswith("VOICE: ")]
    vdir = media / "videos" / src.stem / QUALITY_DIR[a.quality]
    made = sorted(p for p in vdir.glob("*.mp4"))
    if a.scenes:
        made = [p for p in made if p.stem in a.scenes]
    results = []
    for v in made:
        dest = out / f"{src.stem}-{v.stem}.mp4"
        shutil.copy(v, dest)
        dur = probe_duration(dest)
        item = {"scene": v.stem, "video": str(dest), "duration_s": round(dur, 1), "qa_sheet": str(qa_sheet(dest, dur)),
                "layout_warnings": [w.split(" ", 1)[1] for w in layout if w.split(" ", 1)[0] == v.stem]}
        if voice.lower() != "none":
            level = audio_level(dest)
            item["voice"] = voice
            item["audio_mean_db"] = level
            item["voice_warnings"] = [w.split(" ", 1)[1] for w in missing_voice if w.split(" ", 1)[0] == v.stem]
            if level is None or level < -45:
                item["voice_warnings"].append("narration is missing or nearly silent")
            if speech and "error" in speech:
                item["speech_check"] = speech["error"]
            elif speech:
                item["speech_match"] = speech["mean_match"]
                item["speech_flags"] = [{k: f[k] for k in ("said", "heard", "match")}
                                        for f in speech["flagged"] if f.get("scene") in (None, v.stem)]
        if a.gif:
            item["gif"] = str(to_gif(dest))
        results.append(item)
    if not results:
        print("Manim finished but no video was found in " + str(vdir))
        sys.exit(1)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
