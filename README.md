<div align="center">

# Paper Explainer

**Turn any research paper into a narrated, animated lesson, one idea at a time.**

A skill for [Claude Code](https://claude.com/claude-code) and the Claude app. Give it an arXiv id, a URL or a
PDF. It maps the paper, then teaches each key idea with plain-language intuition, a
[Manim](https://www.manim.community/) animation with a voice-over, the paper's own equations and a worked example.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/AIM-IT4/paper-explainer/actions/workflows/ci.yml/badge.svg)](https://github.com/AIM-IT4/paper-explainer/actions/workflows/ci.yml)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-D97757)](#install)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB)](https://www.python.org/)
[![Manim Community](https://img.shields.io/badge/animations-Manim%20CE-4B8BBE)](https://www.manim.community/)
[![Voice: Phonon](https://img.shields.io/badge/voice-Phonon%20(Apache--2.0)-6E7781)](#licences)

![The Hurst exponent falls from 0.85 to 0.12 and the same random path turns rough](docs/demo.gif)

<sub>From the lesson on <i>Volatility is rough</i> (Gatheral, Jaisson &amp; Rosenbaum, arXiv:1410.3394):
the random shocks stay fixed while the Hurst exponent falls, and the path turns rough.</sub>

[Demos](#demos) · [Install](#install) · [Use it](#use-it) · [How it works](#how-it-works) ·
[Configuration](#configuration) · [Contributing](CONTRIBUTING.md)

</div>

## Demos

The skill made every video below. Each folder has the scene source, so you can re-render a
demo or use it as a template. More in [`demos/`](demos/).

<table>
<tr>
<td width="33%" valign="top">
<a href="demos/attention-why-scale/"><img src="demos/attention-why-scale/preview.gif" alt="Softmax weights spread out once the scores are divided by the square root of d_k"></a>
<br><b>Why divide by √d<sub>k</sub>?</b><br>
<i>Attention Is All You Need</i>, Sec. 3.2.1<br>
<sub>Dot products grow like √d<sub>k</sub>. Unscaled, softmax saturates and its gradient vanishes.</sub><br>
<a href="demos/attention-why-scale/attention-why-scale.mp4?raw=true">▶ Watch (1:36)</a> ·
<a href="demos/attention-why-scale/c1_why_scale.py">Source</a>
</td>
<td width="33%" valign="top">
<a href="demos/adam-bias-correction/"><img src="demos/adam-bias-correction/preview.gif" alt="The bias-corrected average sits on the true mean from the first step while the raw average lags"></a>
<br><b>Why Adam corrects its averages</b><br>
<i>Adam</i>, Algorithm 1 and Sec. 3<br>
<sub>Averages that start at zero lag low. Dividing by 1 − β<sup>t</sup> removes the bias.</sub><br>
<a href="demos/adam-bias-correction/adam-bias-correction.mp4?raw=true">▶ Watch (1:47)</a> ·
<a href="demos/adam-bias-correction/c1_bias_correction.py">Source</a>
</td>
<td width="33%" valign="top">
<a href="demos/volatility-is-rough/"><img src="demos/volatility-is-rough/preview.gif" alt="A fractional Brownian path turning rough as H falls"></a>
<br><b>Volatility is rough</b><br>
<i>Gatheral, Jaisson &amp; Rosenbaum</i>, Sec. 1–2<br>
<sub>What the Hurst exponent H means, and how the paper measures H ≈ 0.1 from data.</sub><br>
<a href="demos/volatility-is-rough/volatility-is-rough.mp4?raw=true">▶ Watch (3:08)</a> ·
<a href="demos/volatility-is-rough/c1_c2_rough.py">Source</a>
</td>
</tr>
</table>

## What you get

For each key idea in the paper:

- **Intuition first.** What the idea is for and why it works, in plain language, before any notation.
- **A narrated animation of the mechanism.** Not slides: the idea itself moves on screen. A natural
  voice reads along, in sync with the captions. Light background by default, dark on request.
- **The paper's own equations, symbol by symbol.** For arXiv papers the skill reads the LaTeX
  source, so the equations on screen match the paper exactly, with section and equation numbers.
- **A worked example with real numbers**, computed rather than made up.
- **A check question**, and the lesson adapts to your answer.

Without Manim, the skill falls back to matplotlib animations built from the same storyboard.

## Install

### Claude Code (full experience: videos with narration)

```bash
claude plugin marketplace add AIM-IT4/paper-explainer
claude plugin install paper-explainer@aim-it4
```

Or, inside Claude Code: `/plugin marketplace add AIM-IT4/paper-explainer`, then
`/plugin install paper-explainer@aim-it4`. To update later, run
`claude plugin update paper-explainer@aim-it4`.

### Claude app (claude.ai or desktop)

Download [`paper-explainer.skill`](paper-explainer.skill). In Claude, open
**Customize → Skills**, choose **Add → Upload skill** and pick the file. Code execution
needs to be on. The lessons work fully in the app. Whether videos render depends on what
the app's sandbox can install.

### By hand

Copy `skills/paper-explainer` into `~/.claude/skills/` (or your project's `.claude/skills/`).

### First run

There is nothing to set up by hand. With the Claude Code plugin, the first session you open
starts installing the video tools in the background, so they are usually ready by the time
the lesson reaches its first video. Claude teaches the opening concepts while it runs and
waits only if the install isn't finished yet. Set `PAPER_EXPLAINER_AUTO_SETUP=0` to turn
this off; Claude then offers the install when you first ask for a lesson.

The same install, by hand:

```bash
python3 skills/paper-explainer/scripts/check_setup.py --install
```

- It installs Manim, the narration voice, the speech check and ffmpeg into one folder,
  `~/.paper-explainer` (about 1 GB with the models, a few minutes, once per machine). To
  uninstall, delete that folder and `~/.cache/paper-explainer`.
- It works on macOS, Linux and Windows. On Windows, use `python` instead of `python3`.
- Nothing goes system-wide, with one exception. On Linux it adds the Cairo and Pango libraries
  and LaTeX when it can do so without a password. Otherwise it prints the one command to run.
- LaTeX is optional. Without it, equations are drawn with matplotlib's math renderer.
- If an install fails, the plugin doesn't retry it by itself for 24 hours; run the command
  above to see why.

You need Python 3.10 or newer (or [uv](https://docs.astral.sh/uv/)) and an internet connection
for the first install. Run `check_setup.py` without flags to see what's installed.

## Use it

Just ask:

- "Explain arXiv 1706.03762"
- "Walk me through this paper" (attach a PDF)
- "Animate equation 3 of https://arxiv.org/abs/2106.09685"
- "Section 2 of this paper loses me. Can you break it down?"
- "Why does Adam need bias correction? Show me."

You can also ask for a dark video, a different voice ("use Harper"), no narration, one concept
only, or the whole lesson as a single film. To call the skill by name in Claude Code, type
`/paper-explainer:paper-explainer`.

## How it works

```mermaid
flowchart LR
    A["Paper<br/>arXiv id, URL or PDF"] --> B["fetch_paper.py<br/>LaTeX source, else PDF text"]
    B --> C["Concept map<br/>3–7 ideas in teaching order"]
    C --> D["Per concept<br/>intuition, then a Manim scene"]
    D --> E["render.py<br/>collects the narration"]
    E --> F["tts.py<br/>speaks new lines, cached"]
    F --> G["Manim render<br/>audio timed to captions"]
    G --> H["QA<br/>layout linter, contact sheet,<br/>speech check"]
    H --> I["Video in chat,<br/>equations, example, question"]
```

- **`fetch_paper.py`** downloads the arXiv LaTeX source when there is one (exact equations and
  numbering) and falls back to the PDF text.
- **`paper_scene.py`** is the house style every scene builds on: title cards, captions with
  voice-over, the paper's equations with a source tag, term call-outs and takeaways. It keeps
  everything inside a safe area. Its **layout linter** warns about overlapping, off-frame or
  low-contrast elements before anyone sees the video.
- **`render.py`** runs a quick pass to collect every narrated line, then has **`tts.py`** speak the
  new ones (cached by text). It renders the real video with the audio in sync and writes a QA
  contact sheet for each video. While Manim draws, a **speech check** (faster-whisper)
  transcribes the new lines and flags any the voice got wrong, such as a misread symbol or name.
  Manim's cache is on, so a re-render after a fix takes about half the time.
- **`check_setup.py`** finds or builds the one shared environment, on any OS. The plugin's
  session-start hook runs it in the background the first time.

## Configuration

Mostly you just ask Claude in words. The same options exist as flags and environment variables:

| What | How | Default |
|---|---|---|
| Voice | `render.py --voice phonon:Harper`, `kokoro:af_heart` or `none` (list: `tts.py voices --all`) | `phonon:Miles` |
| Theme | `render.py --theme dark` or `PAPER_THEME=dark` | `light` |
| Quality | `render.py --quality l\|m\|h\|k` (480p15 up to 2160p60) | `m` (720p30) |
| Speaking speed | `render.py --speed 1.1` | `1.0` |
| GIF copy | `render.py --gif` | off |
| Speech check | `render.py --no-check` to skip it | on |
| Automatic first-session install | `PAPER_EXPLAINER_AUTO_SETUP=0` to turn it off | on |
| One film | `render.py --concat lesson.mp4 a.mp4 b.mp4` | |
| Install folder | `PAPER_EXPLAINER_HOME` | `~/.paper-explainer` |
| Voice cache | `PAPER_EXPLAINER_CACHE` | `~/.cache/paper-explainer` |
| Manim binary | `MANIM_BIN` | found automatically |

Re-render a demo yourself:

```bash
python3 skills/paper-explainer/scripts/render.py demos/attention-why-scale/c1_why_scale.py
```

## Repository layout

```
.claude-plugin/        plugin and marketplace manifests
hooks/hooks.json       first-session background install of the video tools
skills/paper-explainer/
  SKILL.md             the teaching workflow Claude follows
  assets/              paper_scene.py (house style + layout linter), palette.py
  references/          teaching guide, Manim recipes and gotchas
  scripts/             fetch_paper, render, tts, check_setup, skill_env
demos/                 example lessons: scene source, video, preview
tests/                 fast checks that need no Manim install
paper-explainer.skill  the same skill, packaged for the Claude app
```

## Contributing

Bug reports, paper requests and pull requests are welcome. New demos and Manim recipes help the
most. See [CONTRIBUTING.md](CONTRIBUTING.md) to get set up, and the
[Code of Conduct](CODE_OF_CONDUCT.md).

## Licences

| Part | Licence |
|---|---|
| This project (skill, scripts, demo scenes and videos) | MIT |
| Manim Community (animation) | MIT |
| Phonon 31m by Gradium (default narrator, "Miles") | Apache-2.0 |
| Kokoro-82M (optional voice) | Apache-2.0 |
| OmniVoice (optional voice, only when asked for) | CC-BY-NC, personal use only |

Voice models download from Hugging Face on first use. This repo contains no model weights.
The papers belong to their authors. The demos quote short equations from them for teaching
and link to the originals.

## Acknowledgements

Built on [Manim Community](https://www.manim.community/),
[Phonon](https://github.com/gradium-ai/xn-ptts) by Gradium,
[Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) and [pypdf](https://github.com/py-pdf/pypdf).
The demos explain papers by Vaswani et al. (2017), Kingma &amp; Ba (2014) and
Gatheral, Jaisson &amp; Rosenbaum (2014).
