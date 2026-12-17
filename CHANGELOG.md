# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Automatic setup: the plugin's session-start hook installs the video tools in the background
  the first time, so the first video doesn't wait for an install. `PAPER_EXPLAINER_AUTO_SETUP=0`
  turns it off; after a failed install it waits a day before trying again.
- `check_setup.py --prefetch` (start the install in the background) and `--wait` (wait for it).
- The speech check now runs inside every narrated render, in parallel with Manim, and its
  results appear in the render's JSON as `speech_match` and `speech_flags`.
- A short PaperScene API summary in SKILL.md, so Claude writes scenes without reading the source.

### Changed
- The speech check uses faster-whisper (CTranslate2, int8) instead of PyTorch + transformers:
  it installs with everything else, needs no PyTorch (about 800 MB less) and transcribes a
  lesson's lines in seconds. Transcripts are cached, so re-renders only check new lines.
- `render.py` renders at 720p by default and keeps Manim's cache on: one render at the quality
  you send, and re-renders after a fix take about half the time.

### Fixed
- A caption or title card with a zero wait no longer stops the render.
- Narration tip: respell names the way people say them ("Lora" for LoRA, which the voice
  otherwise reads as "Lower A").

## [1.0.0] - 2026-12-17

### Added
- The `paper-explainer` skill: maps a paper, then teaches it one concept at a time with
  intuition, a narrated Manim animation, the paper's own equations, a worked example and a
  check question.
- `fetch_paper.py`: arXiv LaTeX source with exact equations and numbering, PDF text as fallback.
- `paper_scene.py` house style with a layout linter (off-frame, overlap and low-contrast warnings).
- Narration with the Phonon voice "Miles" by default (Apache-2.0); Kokoro and OmniVoice optional.
- Light theme by default, dark on request.
- One-command install (`check_setup.py --install`) for macOS, Linux and Windows.
- Claude Code plugin marketplace and a `.skill` package for the Claude app.
- Demos: attention scaling, Adam bias correction and rough volatility.

[Unreleased]: https://github.com/AIM-IT4/paper-explainer/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/AIM-IT4/paper-explainer/releases/tag/v1.0.0
