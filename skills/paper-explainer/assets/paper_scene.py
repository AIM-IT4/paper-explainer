"""House style for paper-explainer animations (Manim Community >= 0.18).

Put this file on the Python path (scripts/render.py does it for you) and write:

    from paper_scene import *

    class C1_Roughness(PaperScene):
        def construct(self):
            self.title_card("1 · What 'rough' means", "the Hurst exponent H",
                            ref="Sec. 1.2, Eq. (1)")
            e = self.equation(r"\\mathbb{E}[|W^H_{t+\\Delta}-W^H_t|^q]", "=",
                              r"K_q", r"\\Delta^{qH}")
            self.play(Write(e))
            self.explain_term(e[3], "small H: increments stay big as Δ shrinks")
            self.caption("Small H means a rough path.")
            self.takeaway("Log-volatility has H ≈ 0.1: rougher than Brownian motion.")

Colours: use the palette names (INK, MUTED, ACCENT, C_BLUE ... SERIES), never raw
Manim colours like WHITE or YELLOW: they vanish on the light background. The layout
check warns about any stroke or text with too little contrast.

Frame: 14.2 x 8 units, origin at the centre. Keep content inside x in [-6.7, 6.7],
y in [-2.55, 3.45] (SAFE_LEFT ... SAFE_BOTTOM below); the bottom strip is reserved for
captions, the top-left for the header and the top-right for the source tag.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import textwrap
import wave
from pathlib import Path

import numpy as np
from manim import *  # noqa: F401,F403  (re-exported on purpose)

# ------------------------------------------------------------------ palette
# Light theme by default; PAPER_THEME=dark (render.py --theme dark) for the dark one.
from palette import (ACCENT, BG, C_BLUE, C_GREEN, C_ORANGE, C_PURPLE, C_RED, INK,  # noqa: E402
                     MUTED, SERIES, THEME, contrast)

config.background_color = BG
if THEME == "light":
    # Manim's defaults are made for a black background: white shapes, yellow graphs.
    # Re-point them at the palette so nothing drawn with defaults disappears.
    VMobject.set_default(color=INK)
    for _cls in (Dot, Rectangle, Annulus, Sector):
        _cls.set_default(color=INK)
    for _cls in (Polygon, RegularPolygon):
        _cls.set_default(color=C_BLUE)
    FunctionGraph.set_default(color=C_BLUE)
    SurroundingRectangle.set_default(color=ACCENT)
    Circle.set_default(color=C_RED)

# Safe area for content: captions own the strip below SAFE_BOTTOM.
SAFE_LEFT, SAFE_RIGHT, SAFE_TOP, SAFE_BOTTOM = -6.7, 6.7, 3.45, -2.55

# ------------------------------------------------------------------ narration
# scripts/render.py sets these. With a voice, every caption, term label, title card and
# takeaway is spoken; the scene waits for the audio, so voice and picture stay in sync.
VOICE = os.environ.get("PAPER_SCENE_VOICE", "").strip()
if VOICE.lower() in ("none", "off", "0"):
    VOICE = ""
TTS_CACHE = Path(os.environ.get("PAPER_SCENE_TTS_CACHE", Path.home() / ".cache/paper-explainer/tts"))
COLLECT = os.environ.get("PAPER_SCENE_COLLECT", "")  # first pass: only record what will be said

_GREEK = {"α": "alpha", "β": "beta", "γ": "gamma", "Γ": "gamma", "δ": "delta", "Δ": "delta", "ε": "epsilon",
          "ζ": "zeta", "η": "eta", "θ": "theta", "κ": "kappa", "λ": "lambda", "μ": "mu", "ν": "nu", "ξ": "xi",
          "π": "pi", "ρ": "rho", "σ": "sigma", "Σ": "sigma", "τ": "tau", "φ": "phi", "χ": "chi", "ψ": "psi",
          "ω": "omega", "Ω": "omega", "Ĥ": "H hat"}
_SPEECH_RULES = [
    (r"\be\.g\.", "for example"), (r"\bi\.e\.", "that is"), (r"\bvs\.?(?=\s)", "versus"),
    (r"\bEqs?\.\s*\(?(\d+)\)?", r"equation \1"), (r"\bSec\.\s*", "section "), (r"\bFig\.\s*", "figure "),
    (r"\bThm\.\s*", "theorem "), (r"(\d)\s*[–-]\s*(\d)", r"\1 to \2"),
    (r"√\s*\(([^)]+)\)", r"square root of \1"), (r"√\s*", "square root of "),
    (r"\^\(([^)]+)\)", r" to the power \1"), (r"\^\{([^}]+)\}", r" to the power \1"), (r"\^(\w+)", r" to the power \1"),
    (r"_\{([^}]+)\}", r" \1"), (r"_(\w)", r" \1"),
    (r"\b1/2\b", "one half"), (r"\b1/3\b", "one third"), (r"\b1/4\b", "one quarter"), (r"(\w)\s*/\s*(\w)", r"\1 over \2"),
    ("≈", " approximately "), ("≤", " at most "), ("≥", " at least "), ("≠", " not equal to "),
    ("±", " plus or minus "), ("∝", " proportional to "), ("→", " goes to "), ("∞", " infinity "),
    ("×", " times "), ("·", " times "), ("−", " minus "), ("=", " equals "), ("%", " percent"),
    (r"\b([a-z])([A-Z])\b", r"\1 \2"),
    ("…", ", "), (r"\.\.\.", ", "),
    # keep apostrophes (that's, paper's) but drop quote marks ('rough' -> rough)
    (r"(?<=[A-Za-z])[’'](?=[A-Za-z])", "\x00"), (r"[*'\"‘’“”]", ""), ("\x00", "'"),
    (r"\s+([,.;:!?])", r"\1"), (r"\s+", " "),
]


def speakable(text: str) -> str:
    """Turn caption text into something a TTS voice reads correctly:
    'ζ_q ≈ q·H' -> 'zeta q approximately q times H'. Pass say=... to override."""
    # f(x) -> "f of x" first, while names like m, N or ψ still touch their bracket
    text = re.sub(r"([A-Za-zΑ-Ωα-ωĤ]+)\(([^()]{1,24})\)", r"\1 of \2", text)
    for k, v in _GREEK.items():
        text = text.replace(k, f" {v} ")
    for pat, rep in _SPEECH_RULES:
        text = re.sub(pat, rep, text)
    return text.strip()


def _wav_seconds(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / float(w.getframerate())


# ------------------------------------------------------------------ LaTeX
HAS_LATEX = bool(shutil.which("latex") and shutil.which("dvisvgm")) and not os.environ.get("PAPER_SCENE_NO_LATEX")

TEMPLATE = TexTemplate()
TEMPLATE.add_to_preamble(r"\usepackage{amsmath}\usepackage{amssymb}\usepackage{bm}")
config.tex_template = TEMPLATE


def add_macros(preamble: str) -> None:
    r"""Add the paper's own macros, e.g. add_macros(r"\newcommand{\E}{\mathbb{E}}").

    Papers define shorthands (\E, \p, \R ...) in their preamble; copy the ones you
    use from paper.tex so the equation on screen matches the paper verbatim.
    """
    TEMPLATE.add_to_preamble(preamble)
    config.tex_template = TEMPLATE


def _mathtext_part(tex: str, size: float, color: str) -> Mobject:
    """Fallback without LaTeX: render with matplotlib mathtext (subset of LaTeX)."""
    try:
        from matplotlib import mathtext
    except ImportError:
        return Text(tex, font_size=size * 0.8, color=color)
    fd, path = tempfile.mkstemp(suffix=".svg")
    os.close(fd)
    mathtext.math_to_image(f"${tex}$", path, format="svg", dpi=72)
    mob = SVGMobject(path, stroke_width=0).set_fill(color, 1).set_stroke(width=0)
    mob.scale_to_fit_height(max(0.18, mob.height) * size / 48)
    return mob


def math(*parts: str, size: float = 44, color: str = INK) -> Mobject:
    """Indexable maths: math("a", "=", "b")[2] is the 'b'. Falls back to mathtext."""
    if HAS_LATEX:
        return MathTex(*parts, font_size=size, color=color)
    mobs = [_mathtext_part(p, size, color) for p in parts if p.strip()]
    return VGroup(*mobs).arrange(RIGHT, buff=0.12)


def _wrap(text: str, width: int) -> str:
    """Wrap at `width` characters without leaving one short word alone on the last line."""
    lines = textwrap.wrap(text, width) or [""]
    if len(lines) > 1 and len(lines[-1]) < 0.35 * width:
        for w in range(width - 1, int(width * 0.6), -1):
            alt = textwrap.wrap(text, w)
            if len(alt) == len(lines) and len(alt[-1]) >= 0.35 * w:
                return "\n".join(alt)
    return "\n".join(lines)


def words(text: str, size: float = 30, color: str = INK, width: int = 0, **kw) -> Text:
    """Plain text; wraps at `width` characters when width > 0."""
    if width:
        text = "\n".join(_wrap(p, width) for p in text.split("\n"))
    return Text(text, font_size=size, color=color, line_spacing=0.9, **kw)


def reading_time(text: str) -> float:
    """Seconds a viewer needs to read `text` comfortably."""
    return max(1.6, 0.8 + len(text.split()) / 3.0)


def polyline(axes: Axes, xs, ys, color: str = C_BLUE, width: float = 2.5) -> VMobject:
    """Fast curve through data points (simulations, empirical series)."""
    pts = [axes.c2p(float(x), float(y)) for x, y in zip(xs, ys)]
    return VMobject(stroke_color=color, stroke_width=width).set_points_as_corners(pts)


def fit_in_frame(mob: Mobject, left=SAFE_LEFT, right=SAFE_RIGHT, top=SAFE_TOP, bottom=SAFE_BOTTOM) -> Mobject:
    """Shrink `mob` if it is bigger than the safe area, then nudge it inside."""
    if mob.width > right - left:
        mob.scale_to_fit_width(right - left)
    if mob.height > top - bottom:
        mob.scale_to_fit_height(top - bottom)
    dx = max(0, left - mob.get_left()[0]) - max(0, mob.get_right()[0] - right)
    dy = max(0, bottom - mob.get_bottom()[1]) - max(0, mob.get_top()[1] - top)
    return mob.shift(dx * RIGHT + dy * UP)


def legend(items: list[tuple[str, str]], size: float = 22) -> VGroup:
    """items = [(label, colour), ...] -> small vertical legend."""
    rows = VGroup(*[
        VGroup(Line(ORIGIN, 0.45 * RIGHT, color=c, stroke_width=5), Text(t, font_size=size, color=INK)).arrange(RIGHT, buff=0.15)
        for t, c in items
    ]).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
    return rows


# ------------------------------------------------------------------ scene
class PaperScene(Scene):
    """Scene with captions, title cards, a header, source tags and takeaways."""

    caption_width = 66      # characters per caption line
    caption_size = 26

    def setup(self) -> None:
        super().setup()
        self._caption: Mobject | None = None
        self._header: Mobject | None = None
        self._tag: Mobject | None = None
        self._warned: set = set()

    # ---- layout lint ------------------------------------------------
    def play(self, *args, **kwargs):
        super().play(*args, **kwargs)
        self._lint()

    def _lint(self) -> None:
        """Print 'LAYOUT:' warnings for content off-frame, under the caption, or
        too faint to see on the background.

        scripts/render.py collects them into its JSON summary. Fix every one
        before sending: they are the usual cause of an unreadable frame.
        """
        fw, fh = config.frame_width / 2, config.frame_height / 2
        fixed = {id(m) for m in (self._caption, self._header, self._tag) if m is not None}
        for m in self.mobjects:
            if id(m) in fixed or (m.width < 1e-3 and m.height < 1e-3):
                continue
            l, r, b, t = m.get_left()[0], m.get_right()[0], m.get_bottom()[1], m.get_top()[1]
            problems = []
            if l < -fw - 0.02 or r > fw + 0.02 or b < -fh - 0.02 or t > fh + 0.02:
                problems.append("off-frame")
            cap = self._caption
            if cap is not None and b < cap.get_top()[1] - 0.05 and r > cap.get_left()[0] and l < cap.get_right()[0]:
                problems.append("under the caption")
            faint = self._faint_colour(m)
            if faint:
                problems.append(f"low contrast ({faint} on {BG}; use INK, MUTED, ACCENT or C_*)")
            for p in problems:
                key = (p, self._name(m))
                if key not in self._warned:
                    self._warned.add(key)
                    when = getattr(self.renderer, "time", 0.0)
                    print(f"LAYOUT: {type(self).__name__} t={when:.1f}s {p}: {key[1]}", file=sys.stderr)

    @staticmethod
    def _faint_colour(m: Mobject) -> str | None:
        """First stroke, or text/dot fill, whose contrast with BG is under 2:1.
        Fills of outlined shapes (heatmap cells, areas) may be pale on purpose."""
        for sub in m.get_family():
            if sub.submobjects or not isinstance(sub, VMobject) or isinstance(sub, BackgroundRectangle) \
                    or len(sub.points) == 0:
                continue
            stroked = sub.get_stroke_width() > 0 and sub.get_stroke_opacity() > 0.3
            if stroked:
                c = sub.get_stroke_color().to_hex()
            elif sub.get_fill_opacity() > 0.5:
                c = sub.get_fill_color().to_hex()
            else:
                continue
            if c.upper() != BG.upper() and contrast(c, BG) < 2.0:
                return c
        return None

    @staticmethod
    def _name(m: Mobject) -> str:
        for sub in m.get_family():
            if isinstance(getattr(sub, "tex_string", None), str):
                return f"math '{sub.tex_string[:50]}'"
            txt = getattr(sub, "original_text", None) or getattr(sub, "text", None)
            if isinstance(txt, str) and txt:
                return f"text '{txt[:50]}'"
        return type(m).__name__

    # ---- voice ------------------------------------------------------
    def say(self, text: str) -> float:
        """Start speaking `text` now (no caption). Returns the audio length in seconds
        (0 when narration is off), so you can time an animation to it:
            d = self.say("Watch the path roughen."); self.play(H.animate.set_value(0.1), run_time=max(d, 2))
        """
        if not VOICE or not text.strip():
            return 0.0
        spoken = speakable(text)
        key = hashlib.sha1(f"{VOICE}|{spoken}".encode()).hexdigest()[:16]
        if COLLECT:
            with open(COLLECT, "a") as f:
                f.write(json.dumps({"key": key, "text": spoken, "scene": type(self).__name__}) + "\n")
            return 0.0
        wav = TTS_CACHE / f"{key}.wav"
        if not wav.exists():
            print(f"VOICE: {type(self).__name__} no audio for: {spoken[:70]}", file=sys.stderr)
            return 0.0
        self.add_sound(str(wav))
        return _wav_seconds(wav)

    # ---- framing ----------------------------------------------------
    def title_card(self, title: str, subtitle: str | None = None, ref: str | None = None, hold: float = 1.8,
                   say: str | None = None) -> None:
        """Full-screen opener, then leaves `title` as a small header top-left."""
        t = words(title, size=46, width=34)
        group = VGroup(t)
        if subtitle:
            group.add(words(subtitle, size=30, color=MUTED, width=50))
        if ref:
            group.add(words(f"From the paper: {ref}", size=22, color=ACCENT))
        group.arrange(DOWN, buff=0.35)
        if say is None:
            m = re.match(r"\s*(\d+)\s*[·.:)-]\s*(.*)", title)
            say = (f"Part {m.group(1)}. {m.group(2)}." if m else f"{title}.") + (f" {subtitle}." if subtitle else "")
        spoken = self.say(say)
        self.play(FadeIn(group, shift=0.2 * UP), run_time=0.8)
        self._hold(max(hold, spoken - 0.8 + 0.3))
        self.play(FadeOut(group), run_time=0.5)
        self.header(title)
        if ref:
            self.source_tag(ref)

    def header(self, text: str) -> None:
        new = words(text, size=24, color=MUTED).to_corner(UL, buff=0.35)
        if new.width > 8.5:
            new.scale_to_fit_width(8.5).to_corner(UL, buff=0.35)
        self._swap("_header", new)

    def source_tag(self, text: str) -> None:
        """Where on the page this comes from, e.g. 'Sec. 2.1, Eq. (3)'."""
        new = words(text, size=20, color=ACCENT).to_corner(UR, buff=0.35)
        self._swap("_tag", new)

    def _swap(self, attr: str, new: Mobject) -> None:
        old = getattr(self, attr)
        setattr(self, attr, new)
        anims = [FadeIn(new)]
        if old is not None:
            anims.append(FadeOut(old))
        self.play(*anims, run_time=0.4)

    # ---- narration --------------------------------------------------
    def _hold(self, seconds: float) -> None:
        """Wait, but accept 0 (Manim raises on a zero-length wait)."""
        if seconds > 1e-3:
            self.wait(seconds)

    def caption(self, text: str, wait: float | None = None, color: str = INK, say: str | None = None) -> None:
        """Subtitle at the bottom, replacing the previous one. With narration on it is
        spoken (or `say` is spoken instead) and held until the voice finishes;
        otherwise it is held for reading time."""
        spoken = self.say(text if say is None else say)
        new = words(text, size=self.caption_size, color=color, width=self.caption_width)
        if new.width > 13:
            new.scale_to_fit_width(13)
        new.to_edge(DOWN, buff=0.3)
        new.add_background_rectangle(color=BG, opacity=0.85, buff=0.12)
        old, self._caption = self._caption, new
        anims = [FadeIn(new, shift=0.1 * UP)]
        if old is not None:
            anims.append(FadeOut(old))
        self.play(*anims, run_time=0.4)
        hold = reading_time(text) if wait is None else wait
        if spoken:
            hold = max(spoken - 0.4 + 0.35, wait or 0.0)
        self._hold(hold)

    def clear_caption(self) -> None:
        if self._caption is not None:
            old, self._caption = self._caption, None
            self.play(FadeOut(old), run_time=0.3)

    # ---- maths ------------------------------------------------------
    def equation(self, *parts: str, size: float = 44, color: str = INK) -> Mobject:
        """Build (not play) an indexable equation; pass the paper's LaTeX in parts."""
        return math(*parts, size=size, color=color)

    def explain_term(self, part: Mobject, label: str, color: str = ACCENT, direction=DOWN, width: int = 34,
                     say: str | None = None) -> VGroup:
        """Box one part of an equation and attach a short label (spoken when narration
        is on; pass `say` to speak a fuller sentence). Returns the group to fade later."""
        box = SurroundingRectangle(part, color=color, buff=0.08, corner_radius=0.05)
        lab = words(label, size=24, color=color, width=width)
        sides = []
        for d in (direction, -direction, DOWN, UP, RIGHT, LEFT):   # asked-for side first, then the rest
            if not any(np.allclose(d, s) for s in sides):
                sides.append(d)
        self._place_free(lab, box, part, sides)
        spoken = self.say(label if say is None else say)
        self.play(Create(box), FadeIn(lab, shift=0.1 * direction), run_time=0.7)
        self.wait(max(spoken - 0.7 + 0.35, 0.5) if spoken else reading_time(label))
        return VGroup(box, lab)

    def _place_free(self, mob: Mobject, anchor: Mobject, owner: Mobject, directions) -> Mobject:
        """Put `mob` next to `anchor` on the first side that stays in the safe area
        and overlaps no other content. Each side is tried centred, then aligned to
        either edge. Inside the mobject that contains `owner` (usually the equation),
        only `owner` itself is ignored: the label must still clear the other glyphs."""
        def box(m):
            return m.get_left()[0], m.get_right()[0], m.get_bottom()[1], m.get_top()[1]

        def visible(m):
            return m.width > 1e-3 or m.height > 1e-3

        fixed = {id(m) for m in (self._caption, self._header, self._tag) if m is not None}
        skip = {id(x) for x in owner.get_family()}
        others = []
        for m in self.mobjects:
            if id(m) in fixed or not visible(m):
                continue
            family = m.get_family()
            if id(owner) in {id(x) for x in family}:
                others += [box(x) for x in family
                           if not x.submobjects and id(x) not in skip and visible(x)]
            else:
                others.append(box(m))
        for d in directions:
            edges = (ORIGIN, LEFT, RIGHT) if abs(d[1]) >= abs(d[0]) else (ORIGIN, UP, DOWN)
            for edge in edges:
                mob.next_to(anchor, d, buff=0.25, aligned_edge=edge)
                l, r, b, t = box(mob)
                inside = l >= SAFE_LEFT and r <= SAFE_RIGHT and b >= SAFE_BOTTOM and t <= SAFE_TOP
                clear = all(r < ol or l > orr or t < ob or b > ot for ol, orr, ob, ot in others)
                if inside and clear:
                    return mob
        mob.next_to(anchor, directions[0], buff=0.25)
        return fit_in_frame(mob)

    # ---- endings ----------------------------------------------------
    def clear_stage(self, keep: tuple = ()) -> None:
        """Fade out everything except header, tag, caption and `keep`."""
        persistent = {id(m) for m in (self._header, self._tag, self._caption, *keep) if m is not None}
        gone = [m for m in self.mobjects if id(m) not in persistent]
        if gone:
            self.play(*[FadeOut(m) for m in gone], run_time=0.5)

    def takeaway(self, text: str, label: str = "Takeaway", say: str | None = None) -> None:
        """Closing card: the one sentence the viewer should remember."""
        self.clear_caption()
        self.clear_stage()
        head = words(label.upper(), size=22, color=ACCENT)
        body = words(text, size=36, width=40)
        card = VGroup(head, body).arrange(DOWN, buff=0.3)
        frame = SurroundingRectangle(card, color=ACCENT, buff=0.4, corner_radius=0.15)
        spoken = self.say(f"{label}. {text}" if say is None else say)
        self.play(FadeIn(card, shift=0.2 * UP), Create(frame), run_time=0.8)
        self.wait(max(reading_time(text) + 1.0, spoken - 0.8 + 1.0))
