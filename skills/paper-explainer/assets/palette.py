"""Colours for paper-explainer videos. No Manim needed, so matplotlib animations can
use the same palette:  from palette import BG, INK, MUTED, ACCENT, SERIES

The theme comes from $PAPER_THEME: "light" (default) or "dark". scripts/render.py
sets it from --theme. Every colour has at least 4.5:1 contrast with its background.
"""

import os

THEMES = {
    "light": dict(BG="#FAFAF7", INK="#1F2328", MUTED="#59636E", ACCENT="#9A6700",
                  C_BLUE="#0969DA", C_ORANGE="#BC4C00", C_GREEN="#1A7F37",
                  C_PURPLE="#8250DF", C_RED="#CF222E"),
    "dark": dict(BG="#0F1117", INK="#E6EDF3", MUTED="#8B949E", ACCENT="#F2CC60",
                 C_BLUE="#58A6FF", C_ORANGE="#FFA657", C_GREEN="#3FB950",
                 C_PURPLE="#D2A8FF", C_RED="#FF7B72"),
}

THEME = os.environ.get("PAPER_THEME", "light").strip().lower()
if THEME not in THEMES:
    THEME = "light"
_p = THEMES[THEME]

BG = _p["BG"]
INK = _p["INK"]            # body text, axes, default strokes
MUTED = _p["MUTED"]        # secondary text, gridlines, de-emphasised curves
ACCENT = _p["ACCENT"]      # the thing to look at right now
C_BLUE = _p["C_BLUE"]
C_ORANGE = _p["C_ORANGE"]
C_GREEN = _p["C_GREEN"]
C_PURPLE = _p["C_PURPLE"]
C_RED = _p["C_RED"]
SERIES = [C_BLUE, C_ORANGE, C_GREEN, C_PURPLE, C_RED]


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio between two hex colours (1 = invisible, 21 = black on white)."""
    def lum(h: str) -> float:
        h = h.lstrip("#")[:6]
        rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)
