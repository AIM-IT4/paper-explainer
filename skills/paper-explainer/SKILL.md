---
name: paper-explainer
description: Turns a research paper into an interactive, animated walkthrough. It maps the paper, then teaches it one concept at a time with plain-language intuition, a narrated Manim animation of the mechanism, the paper's own equations decoded symbol by symbol, a worked numeric example and a check question, adapting to the reader's answers. arXiv papers are fetched with their LaTeX source so equations are exact. Use this whenever someone shares a paper (arXiv ID or link, PDF, DOI or title) and wants to understand, study, learn, teach, present, replicate or critique it; whenever they say a paper is dense, confusing or hard to follow; or when they ask to explain, break down, ELI5, visualise or animate a paper, a section or an equation from one, even if they never mention Manim or animation.
---

# Paper Explainer

Dense papers are hard because they compress three things at once: a *mechanism* (what
actually happens), a *notation* (how the authors write it), and a *claim* (what they say
it proves). This skill pulls those apart and walks the reader through them one concept
at a time. Each concept gets a short animation where seeing the mechanism move does
the explaining that a paragraph can't.

By the end of a session the reader should be able to:
- state the paper's main idea and result in two sentences
- read its key equation aloud and say what every symbol does
- reproduce a small worked example
- say what the evidence does and doesn't support

Bundled files. Paths in this file are relative to the skill's folder,
`${CLAUDE_SKILL_DIR}`; run the scripts from there or prefix that path. On Windows, use
`python` where this file says `python3`.
- `scripts/check_setup.py`: checks what this machine can render; `--install` sets
  everything up in one command (the plugin starts it by itself at session start)
- `scripts/fetch_paper.py`: fetches the paper and its LaTeX
- `scripts/render.py`: renders scenes with narration, checks layout and speech, and stitches videos together
- `scripts/tts.py`: free text-to-speech voices (Phonon, Kokoro, OmniVoice) and the speech check
- `assets/paper_scene.py`: house-style base class for every animation
- `assets/palette.py`: the colours (light theme by default, dark on request)
- `references/manim_patterns.md`: 11 tested scene recipes and the Manim gotchas
- `references/teaching.md`: concept-card template, check questions, critique and adapting

## Workflow

### 0. Set up (a 10-second check)
Run `python3 scripts/check_setup.py`. Its last line gives the mode:
- `MODE=manim-latex`: full quality. This is the normal case.
- `MODE=manim-nolatex`: Manim works, and `math()` falls back to matplotlib mathtext.
- `MODE=installing`: the first-session install is still running in the background (the
  plugin starts it when the session opens). Teach steps 1–3 meanwhile, then run
  `python3 scripts/check_setup.py --wait` just before the first render. It waits for
  the install and prints the final mode.
- `MODE=matplotlib`: no Manim. Animate with `matplotlib.animation` using the same
  storyboard (see "Without Manim" below).

The line `VOICE=` gives the narration voice that will be used. `none` means silent videos.

If Manim or the voice is missing and no install is running, start the one-command
install in the background and keep teaching while it runs:
```bash
python3 scripts/check_setup.py --install
```
- It puts Manim, the Miles voice, the speech check, pypdf, matplotlib and ffmpeg into
  one environment, `~/.paper-explainer/venv` (about 1 GB with the models, a few
  minutes, nothing system-wide). It runs once per machine.
- It installs LaTeX and system libraries only where it can do so without a password.
  Otherwise it prints the one command for the reader to run. LaTeX is optional.
- Every script then finds that environment by itself on Linux, macOS and Windows. No one
  activates anything.

Don't stall the lesson on tooling: two install attempts at most, then continue in the
best mode available. The reader came for the paper, not the toolchain.

### 1. Get the paper
```bash
python3 scripts/fetch_paper.py <arXiv id | arXiv URL | PDF URL | local .pdf/.tex/folder> --out papers/<slug>
```
It writes `meta.json`, `paper.pdf`, `paper.txt`, `outline.md` and `equations.md`. For
arXiv it also writes `paper.tex`, the LaTeX with every `\input` inlined.

Read the whole paper before teaching: `outline.md` first, then `paper.tex` (or the PDF
pages). Claims in the introduction are often qualified in later sections, and a route
planned from the abstract alone teaches the wrong emphasis.

When there's no LaTeX, take equations from the PDF pages themselves, not from
`paper.txt`: text extraction garbles subscripts and fractions.

If the user gives only a title or DOI, find the arXiv version or a PDF first. If you
can't get the full text, say so, and work only from what you can actually read.

### 2. Calibrate
You need two things: the reader's **goal** and their **background**.
- Goal: get the gist / understand it properly / implement or replicate it / present or
  critique it.
- Background: what they already know in this field.

If the conversation already tells you, don't ask. Otherwise ask one short question, with
a structured question tool if one is available. The answers set the depth: a quant
replicating a model needs the derivation and code, while someone getting the gist needs
the picture and the result.

### 3. The paper map (first lesson message)
Send this before any animation, so the reader sees the whole route:

```
**In one sentence:** <what the paper does and why it matters>
**Problem:** <the gap or question>   **Key idea:** <the move the authors make>
**Main result:** <the headline claim, with its number, and where it is shown (Table/Fig/Thm)>

**Route** (each stop builds on the previous ones):
1. <Concept>: <why you need it> · Sec. X, Eq. (n) · 🎬
2. ...
(5–8 stops. 🎬 marks the stops that get an animation.)

**Assumed background:** <what you take as known; offer a primer if they lack it>
Start at 1, or jump to a stop?
```

Order stops by dependency, not by section order: the concept the main result relies on
comes first. Leave out related work and minor ablations unless the reader's goal needs
them. Treat the map as a promise: if you change the route later, say so.

### 4. One concept per turn
Each stop is one message. Follow the concept card in `references/teaching.md`; in short:

1. **Question.** The one question this concept answers.
2. **Intuition.** 3–5 plain sentences and at most one analogy, labelled as an analogy.
3. **Animation** (🎬 stops only). Storyboard, scene, render, QA, send. See section 5.
4. **The paper's maths.** The equation exactly as the paper writes it, with its number.
   Then a symbol table (symbol | meaning | typical value or units), then the one step or
   term that carries the idea.
5. **Worked example.** Small concrete numbers, computed by code you actually ran.
6. **Check question.** One question that tests understanding, not recall: predict what
   happens if a parameter changes, spot the hidden assumption, or apply it to a new case.
   Then stop and wait.

End the turn with a one-line menu: `next · deeper · another angle · show code · ask
anything`.

When the reader answers the check question, confirm what's right, correct what isn't, and
if they missed the point, re-explain from a different angle (a new picture or a smaller
example) before moving on. Confusion is information: going over the same explanation
again rarely helps.

### 5. Animations
**Animate a concept when motion or change is the explanation.** For example:
- a parameter's effect (sweep it)
- a process over time (paths, iterations, convergence)
- the geometry behind algebra (areas, projections, gradients)
- terms moving and cancelling in a derivation
- a distribution forming or changing
- data flowing through an architecture
- the baseline and the paper's method compared on the same scale

**Don't animate** names and definitions, results tables (a static chart is better), or
anything that would just be text sliding around.

Steps:
1. **Storyboard first:** 3–6 beats, each with a one-line caption. One idea, 30–75 s,
   ending on a takeaway card. If you need more than about 8 captions, split the concept.
2. **Write the scene** in `papers/<slug>/scenes/cNN_<name>.py`:
   - Start with `from paper_scene import *` and subclass `PaperScene`.
   - Open with `title_card(title, subtitle, ref="Sec. X, Eq. (n)")`, narrate with
     `caption()`, decode terms with `explain_term()`, and close with `takeaway()`.
   - Use the API summary below rather than reading `assets/paper_scene.py`.
   - Copy the closest recipe from `references/manim_patterns.md` (read its section 12,
     the gotchas, the first time).
   - Copy any paper macros you use (`\E`, `\p`, …) from the preamble of `paper.tex` with
     `add_macros()`.
   - Colour only with the palette names: `INK`, `MUTED`, `ACCENT`, `C_BLUE`, `C_ORANGE`,
     `C_GREEN`, `C_PURPLE`, `C_RED`, `SERIES`. Videos have a light background, so Manim's
     own `WHITE` and `YELLOW` would be invisible. The names switch automatically when
     the reader asks for a dark video (`--theme dark`).
3. **Render:** `python3 scripts/render.py <scene.py> <SceneName>`. It renders at 720p,
   the quality you send, so there is no separate draft pass. It prints JSON with the
   video path, a `qa_sheet` PNG and `layout_warnings`, and for narrated videos
   `audio_mean_db`, `voice_warnings`, `speech_match` and `speech_flags`.
4. **QA before the reader sees anything:**
   - Fix every layout warning: off-frame, under the caption, or low contrast (a colour
     that is hard to see on the background).
   - Open the QA sheet (6 frames) and check for overlapping or cut-off text, labels too
     small to read, wrong numbers, and captions that contradict the visual.
   - For a moment that falls between the sheet's frames, grab it with
     `ffmpeg -ss <t> -i video.mp4 -frames:v 1 frame.png`.
   - Read `speech_flags` (see "Check what was said" below).
   - Fix and re-render, up to about 3 times, then ship with a note on anything left.
     Re-renders are about twice as fast: Manim's cache redraws only the animations
     that changed, and only changed lines are re-voiced.
5. **Deliver:** send the mp4 from the last render with whatever tool the environment
   has for sharing files (for example SendUserFile in Claude Code, or a file in the
   outputs folder on claude.ai). If there's none, give the path. Add `--gif` for chat
   apps that don't play mp4, or `--quality h` (1080p) for a video to publish.

**PaperScene at a glance** (everything a scene needs; `from paper_scene import *` also
brings in all of Manim):
- Frame 14.2 × 8 units, origin at the centre. Keep content inside x ∈ [−6.7, 6.7],
  y ∈ [−2.55, 3.45]: captions own the strip below, the header the top-left corner and
  the source tag the top-right.
- `self.title_card(title, subtitle=None, ref=None, say=None)`: full-screen opener; it
  then leaves `title` as the header and `ref` as the source tag.
- `self.caption(text, wait=None, say=None)`: the subtitle, spoken and held until the
  voice ends. `wait=` is a minimum hold in seconds (0 is fine).
- `d = self.say(text)`: speak without a caption; returns the length in seconds (0 when
  silent), to time an animation with `run_time=max(d, 2)`.
- `e = self.equation(*latex_parts, size=44)`: builds (doesn't play) an indexable
  `MathTex`; `e[2]` is the third part. Play it with `self.play(Write(e))`.
- `self.explain_term(e[2], label, direction=DOWN, say=None)`: boxes a part and puts the
  label on a side where it overlaps nothing. Returns the group, to fade out later.
- `self.header(text)`, `self.source_tag("Sec. 4, Eq. (3)")`, `self.clear_caption()`,
  `self.clear_stage(keep=(mob, ...))`.
- `self.takeaway(text, label="Takeaway", say=None)`: clears the stage and ends on a card.
- Module helpers: `math(*parts, size=44)` (the same as `equation`, usable outside the
  scene), `words(text, size=30, color=INK, width=0)` (wraps at `width` characters),
  `polyline(axes, xs, ys, color=C_BLUE)` (fast curve through data), `legend([(label,
  colour), ...])`, `fit_in_frame(mob)`, `add_macros(r"\newcommand{\E}{\mathbb{E}}")`.

**Narration.** With a voice installed, videos are narrated by default. Every `caption()`,
`explain_term()` label, title card and takeaway is spoken, and the scene waits for the
voice.
- **Write the narration as speech, not as read-out captions.** This matters more than
  the voice: a caption read aloud ("zeta q approximately q times H") sounds robotic in
  any voice. Give every caption, title card, term label and takeaway a `say="..."`
  line, written the way a teacher would say it, while the caption keeps the symbols:
  - Use full sentences, contractions and signposts: "Now keep the same random shocks,
    but raise H." "So with a small H, even short gaps carry big moves." "The takeaway: ..."
  - Spell numbers out: "zero point one two five", not 0.125.
  - Write symbols as words ("delta", "zeta q", "m of q and delta").
  - Respell names and acronyms the way people say them: "Lora" for LoRA (the voice
    reads it "Lower A"), "the Dax index" for DAX, "G P T" for GPT.
  - Keep each line to one to three sentences. Long lines are where voices slip.
  - Without `say=`, symbols are still read out automatically (Δ as "delta", `m(q,Δ)` as
    "m of q, delta"). That's a fallback, not the goal.
- **Choose the voice** with `render.py --voice`:

  | Voice | Weights licence | Speed on CPU | Use it for |
  |---|---|---|---|
  | `phonon:Miles` (default, American male; Phonon 31m by Gradium). Other voices: `phonon:Harper`, `phonon:Preston` and more with `tts.py voices`; a Gradium Studio voice file with `phonon:<file>.safetensors` | Apache-2.0 | a whole video in seconds | anything, including published or commercial videos |
  | `kokoro:af_heart` (American female), `kokoro:am_michael` (American male) | Apache-2.0 | about 0.2 s per line | a fallback when Phonon isn't installed |
  | `omnivoice:"male, american accent"` (a designed voice, cloned so it stays consistent) | CC-BY-NC | ~6 s of compute per second of speech on CPU (16 steps; `PAPER_OMNIVOICE_STEPS` to change), fast on a GPU | personal study only, never marketing or paid content |
  | `none` | – | – | silent videos with captions only |

  Before using OmniVoice for anything that will be published, ask the user and explain
  the non-commercial licence. Paid cloud voice services, such as Fish Audio or
  ElevenLabs, spend the user's credits: never use one unless the user explicitly asks
  for that service by name.
- **Sync motion to speech:** `d = self.say("Watch the path roughen.")`, then
  `self.play(..., run_time=max(d, 2))`.
- **Check what was said.** You can't listen to the audio, so the render does it for you:
  it transcribes every new line (faster-whisper) while Manim draws, and lists lines that
  match below 0.8 in `speech_flags`, each with `said` and `heard`. Read the `heard` text,
  not just the score:
  - Homophones such as "Hearst" for Hurst are fine.
  - Numbers written as digits ("0.125" for "zero point one two five") lower the score
    but are fine.
  - A symbol read wrongly, a clipped word, a garbled number or a misread name ("Laura"
    is fine for Lora; "Lower A" for LoRA is not) is not fine. Reword that line's `say=`
    and re-render.
  - Check that `audio_mean_db` is between about −35 and −15 dB.

**Faithfulness: the animation must not lie.**
- Curves come from real functions, and simulations from the paper's model and
  parameters (seeded).
- Equations are copied from the source.
- Any simplification is labelled on screen ("illustrative parameters", "1-D slice",
  "simulated data").
- A beautiful animation of the wrong mechanism is worse than none.

### 6. Wrap-up
When the route is done, or the reader asks for it, give:
- **Cheat sheet:** one line per concept, the key equation(s), and the main result with its
  conditions.
- **Critique:** what the authors claim against what the evidence supports, the key
  assumptions, the limitations, and what would change your mind. Keep the paper's claims
  separate from your assessment (see `references/teaching.md`).
- **The film (optional):** `python3 scripts/render.py --concat papers/<slug>/film.mp4 <videos in route order>`
  stitches every concept into one "paper in N minutes" video.
- **Next reads:** 2–3 papers. Take them from the paper's own bibliography, or name only
  works you're certain exist.

## Accuracy rules
These matter more than polish, because a reader who trusts a wrong explanation is worse
off than one who is still confused.
- Keep "the paper shows…" visibly separate from "intuitively…" and "my reading is…".
- Never invent equations, numbers, results, figure numbers or citations. Equation numbers
  in `equations.md` are counted, so confirm them against the PDF before quoting them.
- Every number in an example or an animation comes from code you ran.
- If a step in the paper is unclear or looks wrong, say exactly which step, give your
  best reading, and flag the uncertainty. Don't smooth it over.

## Adapting as you go
- **Reader lost:** go down a level, with fewer symbols, smaller numbers, a picture before
  the formula, and the prerequisite as a mini-stop.
- **Reader ahead:** skip intuition and go straight to the maths, the edge cases and the
  critique.
- **Question off the route:** answer it, then point back to the map ("back to stop 4").
- **"Just give me the summary":** send the map plus the cheat sheet. The lesson is optional.

## Without Manim
Use the same storyboard with `matplotlib.animation.FuncAnimation`:
- the same colours as the Manim videos: put `assets/` on `sys.path`, then
  `from palette import BG, INK, MUTED, ACCENT, SERIES`
- set `fig.patch.set_facecolor(BG)` and `ax.set_facecolor(BG)`, and draw text and axes in `INK`
- captions as `fig.text` at the bottom
- save with `anim.save("cNN.mp4", writer="ffmpeg", fps=30)`, or with `PillowWriter` for a GIF
- for narration, make each line with `tts.py say "<text>" --out lineN.wav`, then join the
  lines and mux them in with ffmpeg

The teaching value comes from the storyboard and the faithfulness, more than from the
renderer.

## Interactive playground (optional)
When a concept has a knob, offer a one-file HTML page with a slider and a live plot if the
environment can publish or open such a page. A video shows one sweep; a slider lets the
reader find the regime they care about. Examples of knobs: H in rough volatility, the
learning rate in an optimiser, the temperature in softmax.
