# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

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
