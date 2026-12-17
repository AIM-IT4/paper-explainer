# Contributing

Thanks for helping make papers easier to understand. Contributions of every size are welcome.

## Ways to help

- **Add a demo.** A short lesson on one idea from a paper you know well. See
  [demos/README.md](demos/README.md#add-a-demo).
- **Add a Manim recipe** to `skills/paper-explainer/references/manim_patterns.md`: a tested scene
  pattern that teaches a kind of idea well (a distribution changing, a matrix product, a proof step).
- **Report a bug** or a lesson that went wrong, with the paper and what you asked.
- **Request a paper** or a concept you'd like explained.
- **Improve the teaching guide** (`references/teaching.md`) or the docs.

## Set up

```bash
git clone https://github.com/AIM-IT4/paper-explainer
cd paper-explainer
python3 -m pip install pytest
python3 -m pytest                       # fast checks, no Manim needed

python3 skills/paper-explainer/scripts/check_setup.py --install   # to render videos
```

To try your working copy in Claude Code, start it with the plugin loaded from the folder:

```bash
claude --plugin-dir .
```

Then ask for a lesson, or render a scene directly:

```bash
python3 skills/paper-explainer/scripts/render.py demos/attention-why-scale/c1_why_scale.py
```

## Guidelines

**Accuracy comes first.** Every equation, number and claim on screen must match the paper or be
computed in the scene. Cite the section or equation in `source_tag`. Label simulated data as
illustrative. If a single random draw could be cherry-picked, show an average too.

**Scenes**
- Build on `PaperScene` and use its helpers (`title_card`, `caption`, `math`, `explain_term`,
  `takeaway`). They keep the layout, voice-over and contrast consistent.
- Use colours from `palette.py` only (`INK`, `MUTED`, `ACCENT`, `C_BLUE`, ...), so both themes work.
- Render with `--quality m` and look at the QA contact sheet. A scene is done when the JSON
  summary shows no `layout_warnings` and no `voice_warnings`.
- Seed every random draw, so a re-render gives the same video.

**Skill**
- Keep `SKILL.md` under 500 lines. Detail belongs in `references/`.
- Scripts must run on macOS, Linux and Windows with Python 3.10+. Use `skill_env.py` for paths.
- Defaults stay free and permissively licensed. No paid services and no API keys in code.
  A voice whose licence limits use (like OmniVoice, CC-BY-NC) is only used when the reader asks.
- After changing anything under `skills/`, rebuild the Claude app package. The tests check it:
  ```bash
  python3 tools/build_skill.py
  ```

## Pull requests

1. Fork, then branch from `main`.
2. Keep each pull request to one change, and say how you tested it (tests, a render, the QA sheet).
3. Run `python3 -m pytest` before pushing.
4. For a user-visible change, add a line under **Unreleased** in [CHANGELOG.md](CHANGELOG.md).

Releases bump `version` in `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`
together, then tag `vX.Y.Z`.

By contributing you agree that your work is released under the [MIT License](LICENSE), and to
follow the [Code of Conduct](CODE_OF_CONDUCT.md).
