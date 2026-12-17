#!/usr/bin/env python3
"""Narration audio for paper-explainer videos.

Usage:
    tts.py synth --lines LINES.jsonl --voice VOICE --cache DIR [--speed 1.0]
    tts.py say "Some text" --voice VOICE --out out.wav
    tts.py check --lines LINES.jsonl [--cache DIR]   # Whisper transcribes each line, flags mismatches
    tts.py voices

VOICE is BACKEND:SETTING
    phonon:Miles              Phonon 31m by Gradium (default). Weights Apache-2.0, so commercial
                              videos are fine. Very fast on CPU (a whole video in seconds).
                              Installed by check_setup.py --install; this script finds
                              that environment and switches to it by itself.
                              American voices: Miles (default), Harper, Preston, Hadley, Zoey,
                              Easton, Trevor; British: Maeve, Pippa, Hugh, Edwin. All of them:
                              tts.py voices --all
    phonon:<voice.safetensors> a voice designed or cloned in Gradium Studio ("Download for
                              Phonon"). Clone only a voice you have the speaker's consent for.
    kokoro:af_heart           Kokoro-82M. Its weights are Apache-2.0, so commercial videos are fine.
                              Fast on CPU (~0.1-0.3 s per line).
                              American: af_heart (best), af_bella, af_nicole, af_sarah,
                                        am_michael, am_fenrir, am_puck, am_adam
                              British:  bf_emma, bf_isabella, bm_george, bm_fable
    omnivoice:<attributes>    OmniVoice voice design, for example
                              omnivoice:"male, american accent" or
                              omnivoice:"female, low pitch, american accent".
                              Its weights are CC-BY-NC: personal study and research only,
                              never for marketing or paid content. Slow on CPU: at the
                              default 16 diffusion steps, expect about 6 s of compute per
                              second of speech (a 2-minute video takes ~13 min). A GPU makes
                              it fast. Set PAPER_OMNIVOICE_STEPS to trade speed for quality
                              (8 is ~2x faster but slurs numbers more often; 32 is best).
    none                      no narration

LINES.jsonl rows look like {"key": "...", "text": "..."}. Audio is written to
DIR/<key>.wav. Existing files are skipped, so a re-render only synthesises the
lines that changed. Model files are cached in ~/.cache/paper-explainer/.
"""

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill_env import find_python  # noqa: E402

CACHE_ROOT = Path(os.environ.get("PAPER_EXPLAINER_CACHE", Path.home() / ".cache/paper-explainer"))
KOKORO_FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}
# OmniVoice designs a voice once from the attributes, then clones that reference for every
# line, so the narrator sounds the same across a whole video.
OMNI_REF_TEXT = "Hello, and welcome. Today we will read a research paper together, one idea at a time."


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"  downloading {dest.name} (first use only) ...", file=sys.stderr)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "paper-explainer/1.0"})
    with urllib.request.urlopen(req, timeout=600) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    tmp.rename(dest)


def _normalise(audio):
    import numpy as np
    audio = np.asarray(audio, dtype="float32").reshape(-1)
    peak = float(np.abs(audio).max() or 1.0)
    return audio * (0.89 / peak)  # about -1 dBFS


class KokoroVoice:
    def __init__(self, name: str, speed: float):
        from kokoro_onnx import Kokoro
        d = CACHE_ROOT / "kokoro"
        for fname, url in KOKORO_FILES.items():
            if not (d / fname).exists():
                _download(url, d / fname)
        self.tts = Kokoro(str(d / "kokoro-v1.0.onnx"), str(d / "voices-v1.0.bin"))
        self.name, self.speed = name, speed
        self.lang = "en-gb" if name.startswith("b") else "en-us"

    def __call__(self, text: str):
        audio, sr = self.tts.create(text, voice=self.name, speed=self.speed, lang=self.lang)
        return _normalise(audio), sr


class OmniVoiceVoice:
    def __init__(self, attributes: str, speed: float, cache: Path):
        import soundfile as sf
        import torch
        from omnivoice import OmniVoice
        cuda = torch.cuda.is_available()
        torch.set_num_threads(os.cpu_count() or 4)
        print("  loading OmniVoice (first use downloads about 3.3 GB) ...", file=sys.stderr)
        self.model = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cuda:0" if cuda else "cpu",
                                               dtype=torch.float16 if cuda else torch.float32)
        self.speed = speed
        self.steps = int(os.environ.get("PAPER_OMNIVOICE_STEPS", 32 if cuda else 16))
        tag = hashlib.sha1(attributes.encode()).hexdigest()[:10]
        ref = cache / f"omnivoice-ref-{tag}.wav"
        if not ref.exists():
            audio = self.model.generate(text=OMNI_REF_TEXT, instruct=attributes, num_step=32)[0]
            cache.mkdir(parents=True, exist_ok=True)
            sf.write(ref, _normalise(audio), 24000)
            print(f"  designed reference voice '{attributes}' -> {ref.name}", file=sys.stderr)
        self.prompt = self.model.create_voice_clone_prompt(str(ref), ref_text=OMNI_REF_TEXT)

    def __call__(self, text: str):
        audio = self.model.generate(text=text, voice_clone_prompt=self.prompt, num_step=self.steps,
                                    speed=self.speed if self.speed != 1.0 else None)[0]
        return _normalise(audio), 24000


class PhononVoice:
    def __init__(self, voice: str, speed: float):
        import ptts
        self.tts = ptts.TTS(lang="en")
        self.voice = voice or "Miles"
        if self.voice.endswith(".safetensors"):
            self.tts.add_voice("custom", self.voice)
            self.voice = "custom"
        if speed != 1.0:
            print("  note: phonon has no speed control; --speed is ignored", file=sys.stderr)

    def __call__(self, text: str):
        return _normalise(self.tts.synth(text, voice=self.voice)), self.tts.sample_rate


_NEEDS = {"phonon": (("ptts", "soundfile"), "PAPER_PHONON_PYTHON", (".phonon-venv",)),
          "kokoro": (("kokoro_onnx", "soundfile"), "PAPER_TTS_PYTHON", (".tts-venv",)),
          "omnivoice": (("omnivoice", "soundfile"), "PAPER_TTS_PYTHON", (".tts-venv",)),
          "check": (("faster_whisper", "soundfile"), "PAPER_TTS_PYTHON", ())}


def _reexec_for(what: str) -> None:
    """Each engine may live in its own environment. If this interpreter lacks it, run the
    same command with one that has it (arguments and cache are unchanged)."""
    modules, env_var, legacy = _NEEDS[what]
    try:
        for m in modules:
            __import__(m)
        return
    except ImportError:
        pass
    # A venv's python is a symlink to the base interpreter, so paths can't tell them apart;
    # an environment flag stops a second hop instead.
    py = None if os.environ.get("PAPER_EXPLAINER_REEXEC") else find_python(*modules, env_var=env_var, legacy=legacy)
    if not py:
        sys.exit(f"{what} is not installed. Run: python3 {Path(__file__).with_name('check_setup.py')} --install")
    os.environ["PAPER_EXPLAINER_REEXEC"] = "1"
    if os.name == "nt":                                 # execv is unreliable on Windows
        sys.exit(__import__("subprocess").run([py, os.path.abspath(__file__), *sys.argv[1:]]).returncode)
    os.execv(py, [py, os.path.abspath(__file__), *sys.argv[1:]])


def _maybe_reexec(voice: str) -> None:
    backend = voice.partition(":")[0]
    if backend in _NEEDS:
        _reexec_for(backend)


def load_voice(voice: str, speed: float, cache: Path):
    backend, _, setting = voice.partition(":")
    if backend == "phonon":
        return PhononVoice(setting, speed)
    if backend == "kokoro":
        return KokoroVoice(setting or "af_heart", speed)
    if backend == "omnivoice":
        return OmniVoiceVoice(setting or "male, american accent", speed, cache)
    sys.exit(f"Unknown voice '{voice}'. Use phonon:<voice>, kokoro:<name>, omnivoice:<attributes> or none.")


def cmd_synth(a) -> None:
    cache = Path(a.cache)
    cache.mkdir(parents=True, exist_ok=True)
    rows, seen = [], set()
    for line in Path(a.lines).read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            if r["key"] not in seen and not (cache / f"{r['key']}.wav").exists():
                seen.add(r["key"])
                rows.append(r)
    if not rows:
        print(json.dumps({"synthesised": 0, "cached": True}))
        return
    _maybe_reexec(a.voice)
    import soundfile as sf
    t0 = time.time()
    speak = load_voice(a.voice, a.speed, cache)
    t1 = time.time()
    total = 0.0
    for i, r in enumerate(rows, 1):
        audio, sr = speak(r["text"])
        sf.write(cache / f"{r['key']}.wav", audio, sr)
        total += len(audio) / sr
        print(f"  [{i}/{len(rows)}] {len(audio) / sr:4.1f}s  {r['text'][:70]}", file=sys.stderr)
    print(json.dumps({"synthesised": len(rows), "audio_s": round(total, 1),
                      "load_s": round(t1 - t0, 1), "synth_s": round(time.time() - t1, 1)}))


def cmd_say(a) -> None:
    _maybe_reexec(a.voice)
    import soundfile as sf
    audio, sr = load_voice(a.voice, a.speed, Path(a.cache))(a.text)
    sf.write(a.out, audio, sr)
    print(json.dumps({"out": a.out, "seconds": round(len(audio) / sr, 2)}))


def _to16k(audio, sr: int):
    """Mono float32 at 16 kHz, the rate Whisper expects (linear resampling is enough here)."""
    import numpy as np
    a = np.asarray(audio, dtype=np.float32)
    if a.ndim > 1:
        a = a.mean(axis=1)
    if sr == 16000:
        return a
    n = int(round(len(a) * 16000 / sr))
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)


def cmd_check(a) -> None:
    """Transcribe the synthesised lines with Whisper (faster-whisper, base.en) and compare
    them with the script. Claude can't listen to its own audio, so this is how mispronounced
    symbols get caught. Transcripts are cached next to the audio: only new lines cost time."""
    _reexec_for("check")
    import difflib
    import re

    import soundfile as sf
    from faster_whisper import WhisperModel

    words = lambda t: re.sub(r"[^a-z0-9 ]", " ", t.lower()).split()
    cache = Path(a.cache)
    rows, seen = [], set()
    for line in Path(a.lines).read_text().splitlines():
        r = json.loads(line) if line.strip() else None
        if r and r["key"] not in seen and (cache / f"{r['key']}.wav").exists():
            seen.add(r["key"])
            rows.append(r)
    model, results = None, []
    for r in rows:
        memo = cache / f"{r['key']}.heard.txt"
        if memo.exists():
            heard = memo.read_text(encoding="utf-8")
        else:
            if model is None:
                model = WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=a.threads)
            audio, sr = sf.read(cache / f"{r['key']}.wav")
            segs, _ = model.transcribe(_to16k(audio, sr), beam_size=1, language="en",
                                       condition_on_previous_text=False, without_timestamps=True)
            heard = " ".join(seg.text.strip() for seg in segs).strip()
            memo.write_text(heard, encoding="utf-8")
        score = difflib.SequenceMatcher(None, words(r["text"]), words(heard)).ratio()
        results.append({"scene": r.get("scene"), "said": r["text"], "heard": heard, "match": round(score, 2)})
        if not a.quiet:
            print(f"{'!!' if score < 0.8 else 'ok'} {score:.2f}  script: {r['text'][:80]}\n            heard: {heard[:80]}")
    scores = [x["match"] for x in results]
    summary = {"lines": len(scores), "mean_match": round(sum(scores) / len(scores), 3) if scores else None,
               "flagged": [x for x in results if x["match"] < 0.8]}
    if a.json:
        Path(a.json).write_text(json.dumps(summary, indent=1), encoding="utf-8")
    if not a.quiet:
        print(json.dumps({k: (len(v) if k == "flagged" else v) for k, v in summary.items()}))


def cmd_voices(a) -> None:
    if not a.all:
        print(__doc__.split("VOICE is")[1].split("LINES.jsonl")[0])
        return
    _reexec_for("phonon")
    import runpy
    sys.argv = ["ptts", "--list-voices"]
    runpy.run_module("ptts", run_name="__main__")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("synth")
    s.add_argument("--lines", required=True)
    s.add_argument("--voice", required=True)
    s.add_argument("--cache", default=str(CACHE_ROOT / "tts"))
    s.add_argument("--speed", type=float, default=1.0)
    s.set_defaults(fn=cmd_synth)
    y = sub.add_parser("say")
    y.add_argument("text")
    y.add_argument("--voice", default="phonon:Miles")
    y.add_argument("--out", default="say.wav")
    y.add_argument("--cache", default=str(CACHE_ROOT / "tts"))
    y.add_argument("--speed", type=float, default=1.0)
    y.set_defaults(fn=cmd_say)
    c = sub.add_parser("check")
    c.add_argument("--lines", required=True)
    c.add_argument("--cache", default=str(CACHE_ROOT / "tts"))
    c.add_argument("--json", help="also write the result (with every flagged line) to this file")
    c.add_argument("--quiet", action="store_true", help="print nothing (use with --json)")
    c.add_argument("--threads", type=int, default=2, help="CPU threads for Whisper")
    c.set_defaults(fn=cmd_check)
    v = sub.add_parser("voices")
    v.add_argument("--all", action="store_true", help="list every Phonon voice in the catalog")
    v.set_defaults(fn=cmd_voices)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
