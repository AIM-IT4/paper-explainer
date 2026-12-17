# Manim patterns for paper concepts

Each block is a complete scene. It assumes `from paper_scene import *` at the top of
the file, and it renders with Manim Community 0.18–0.22. Copy the closest pattern and
change the content. Don't start from a blank file.

## Contents
1. Equation: build it up, then explain its terms
2. Derivation: terms move, cancel and simplify
3. Parameter sweep: one knob, live curve and readout
4. Probability as area under a curve
5. Simulated paths and their terminal distribution
6. Convergence: running estimate and its error band
7. Heatmap: attention, correlation or transition matrices
8. Pipeline or architecture diagram with data flow
9. Algorithm step-through with a state readout
10. Optimisation: contours and iterates
11. Baseline versus the paper's method, side by side
12. Gotchas

---

## 1. Equation: build it up, then explain its terms
Use this for the paper's central equation. Split the LaTeX into parts so that each term
can be boxed.

```python
class P1_Equation(PaperScene):
    def construct(self):
        self.title_card("The pricing PDE", ref="Sec. 2, Eq. (4)")
        e = self.equation(r"\frac{\partial V}{\partial t}", "+",
                          r"\tfrac12\sigma^2 S^2 \frac{\partial^2 V}{\partial S^2}", "+",
                          r"rS\frac{\partial V}{\partial S}", "-", "rV", "=", "0")
        self.play(Write(e), run_time=2)
        for idx, label in [(0, "time decay"), (2, "convexity: gamma earns this"),
                           (4, "drift at the risk-free rate"), (6, "discounting")]:
            g = self.explain_term(e[idx], label)
            self.play(FadeOut(g))
        self.takeaway("Theta pays for gamma: the PDE balances time decay against convexity.")
```

## 2. Derivation: terms move, cancel and simplify
`TransformMatchingTex` moves parts whose LaTeX strings match. Keep the shared terms as
identical parts in both equations.

```python
class P2_Derivation(PaperScene):
    def construct(self):
        self.header("From variance to volatility")
        a = self.equation(r"\mathrm{Var}[X]", "=", r"\mathbb{E}[X^2]", "-", r"\mathbb{E}[X]^2")
        b = self.equation(r"\mathrm{Var}[X]", "=", r"\mathbb{E}[X^2]", r"\quad(\mathbb{E}[X]=0)")
        c = self.equation(r"\sigma", "=", r"\sqrt{\mathbb{E}[X^2]}")
        self.play(Write(a))
        self.caption("For zero-mean returns the second term vanishes ...")
        self.play(TransformMatchingTex(a, b), run_time=1.5)
        self.caption("... so volatility is just the root mean square.")
        self.play(TransformMatchingTex(b, c), run_time=1.5)
        self.wait(1)
```

## 3. Parameter sweep: one knob, live curve and readout
This is the workhorse for "what does this parameter do". `always_redraw` rebuilds the
curve on every frame from the `ValueTracker`.

```python
class P3_Sweep(PaperScene):
    def construct(self):
        self.header("What σ does to the density")
        ax = Axes(x_range=[-4, 4, 1], y_range=[0, 0.9, 0.2], x_length=10, y_length=4.2,
                  axis_config={"color": MUTED, "include_numbers": True, "font_size": 20}).shift(0.3 * UP)
        s = ValueTracker(1.0)
        curve = always_redraw(lambda: ax.plot(
            lambda x: np.exp(-x**2 / (2 * s.get_value()**2)) / (s.get_value() * np.sqrt(2 * np.pi)),
            color=C_BLUE, stroke_width=4))
        readout = always_redraw(lambda: VGroup(
            math(r"\sigma", "=", size=36, color=ACCENT),
            DecimalNumber(s.get_value(), num_decimal_places=2, font_size=36, color=ACCENT)
        ).arrange(RIGHT, buff=0.15).next_to(ax, UP, buff=0.1).align_to(ax, RIGHT))
        self.play(Create(ax), Create(curve), FadeIn(readout))
        self.play(s.animate.set_value(0.5), run_time=2)
        self.caption("Smaller σ: mass concentrates, the peak rises.")
        self.play(s.animate.set_value(2.0), run_time=3)
        self.caption("Larger σ: same total area, spread wider.")
        curve.clear_updaters(); readout.clear_updaters()   # freeze before clear_stage/takeaway
```

## 4. Probability as area under a curve
`ax.get_area` shades the area. Redraw it with a moving bound to show a CDF building up.

```python
class P4_Area(PaperScene):
    def construct(self):
        self.header("P(X > K) is an area")
        ax = Axes(x_range=[-4, 4, 1], y_range=[0, 0.45, 0.1], x_length=10, y_length=4).shift(0.3 * UP)
        pdf = ax.plot(lambda x: np.exp(-x**2 / 2) / np.sqrt(2 * np.pi), color=C_BLUE, stroke_width=4)
        K = ValueTracker(1.5)
        area = always_redraw(lambda: ax.get_area(pdf, x_range=(K.get_value(), 4), color=ACCENT, opacity=0.45))
        kline = always_redraw(lambda: DashedLine(ax.c2p(K.get_value(), 0), ax.c2p(K.get_value(), 0.42), color=ACCENT))
        from math import erf
        tail = lambda k: 0.5 * (1 - erf(k / np.sqrt(2)))           # 1 - N(k)
        prob = always_redraw(lambda: VGroup(math("P(X>K)", "=", size=34, color=ACCENT),
            DecimalNumber(tail(K.get_value()), num_decimal_places=3, font_size=34, color=ACCENT)
        ).arrange(RIGHT, buff=0.15).next_to(ax, UP, buff=0.1))
        self.play(Create(ax), Create(pdf))
        self.play(FadeIn(area), Create(kline), FadeIn(prob))
        self.play(K.animate.set_value(0.0), run_time=3)
        self.caption("Move the strike left: the shaded tail grows to one half at K = 0.")
```

## 5. Simulated paths and their terminal distribution
Use a seeded RNG and the paper's parameters. Draw the paths with a lag, then build a
histogram of the terminal values on the right.

```python
class P5_Paths(PaperScene):
    def construct(self):
        self.header("Monte Carlo: 40 GBM paths")
        rng = np.random.default_rng(3)
        n, steps, T, mu, sig = 40, 120, 1.0, 0.05, 0.25
        dt = T / steps
        z = rng.standard_normal((n, steps))
        S = 100 * np.exp(np.cumsum((mu - 0.5 * sig**2) * dt + sig * np.sqrt(dt) * z, axis=1))
        S = np.hstack([np.full((n, 1), 100.0), S])
        t = np.linspace(0, T, steps + 1)
        ax = Axes(x_range=[0, 1, 0.25], y_range=[50, 180, 25], x_length=7.5, y_length=4.6,
                  axis_config={"color": MUTED, "include_numbers": True, "font_size": 18}).shift(2.2 * LEFT + 0.2 * UP)
        paths = VGroup(*[polyline(ax, t, S[i], color=SERIES[i % 5], width=1.5).set_stroke(opacity=0.7) for i in range(n)])
        self.play(Create(ax))
        self.play(LaggedStart(*[Create(p) for p in paths], lag_ratio=0.05), run_time=4)
        # histogram of S_T, drawn sideways next to the paths
        counts, edges = np.histogram(S[:, -1], bins=10, range=(50, 180))
        bars = VGroup(*[Rectangle(width=0.25 * c, height=ax.c2p(0, edges[i + 1])[1] - ax.c2p(0, edges[i])[1],
                                  fill_color=ACCENT, fill_opacity=0.7, stroke_width=1)
                        .move_to(ax.c2p(1, (edges[i] + edges[i + 1]) / 2), aligned_edge=LEFT).shift(0.3 * RIGHT)
                        for i, c in enumerate(counts)])
        self.play(LaggedStart(*[GrowFromEdge(b, LEFT) for b in bars], lag_ratio=0.1))
        self.caption(f"Terminal prices are lognormal: mean {S[:, -1].mean():.1f} (theory {100*np.exp(mu):.1f}).")
```

## 6. Convergence: running estimate and its error band
This shows an estimator settling down at rate 1/√n. Compute everything in numpy first,
then plot it.

```python
class P6_Convergence(PaperScene):
    def construct(self):
        self.header("Monte Carlo error shrinks like 1/√n")
        rng = np.random.default_rng(0)
        x = rng.standard_normal(4000) ** 2           # E[X] = 1
        n = np.arange(1, len(x) + 1)
        run = np.cumsum(x) / n
        ax = Axes(x_range=[0, 4000, 1000], y_range=[0, 2, 0.5], x_length=10, y_length=4.2,
                  axis_config={"color": MUTED, "include_numbers": True, "font_size": 18}).shift(0.3 * UP)
        band = ax.plot(lambda k: 1 + 2 * np.sqrt(2 / max(k, 1)), x_range=[20, 4000], color=MUTED)
        band2 = ax.plot(lambda k: 1 - 2 * np.sqrt(2 / max(k, 1)), x_range=[20, 4000], color=MUTED)
        truth = DashedLine(ax.c2p(0, 1), ax.c2p(4000, 1), color=C_GREEN)
        est = polyline(ax, n[::10], run[::10], color=ACCENT, width=3)
        self.play(Create(ax), Create(truth))
        self.play(Create(est), Create(band), Create(band2), run_time=4, rate_func=linear)
        self.caption("The estimate stays inside the ±2 standard-error band, which narrows like 1/√n.")
```

## 7. Heatmap: attention, correlation or transition matrices
Draw a grid of squares coloured by value, then highlight one row to show what a query
attends to.

```python
class P7_Heatmap(PaperScene):
    def construct(self):
        self.header("Attention weights: each row sums to 1")
        tokens = ["the", "vol", "is", "rough"]
        rng = np.random.default_rng(1)
        logits = rng.normal(size=(4, 4)) + 2 * np.eye(4)
        A = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
        lo, hi = ManimColor(BG), ManimColor(C_BLUE)
        cells = VGroup(*[Square(0.9, stroke_color=MUTED, stroke_width=1,
                                fill_color=interpolate_color(lo, hi, A[i, j]), fill_opacity=1)
                         for i in range(4) for j in range(4)]).arrange_in_grid(4, 4, buff=0)
        # dark cells get background-coloured digits, pale cells get ink: readable in both themes
        nums = VGroup(*[words(f"{A[i, j]:.2f}", size=22, color=BG if A[i, j] > 0.55 else INK).move_to(cells[4 * i + j])
                        for i in range(4) for j in range(4)])
        rows = VGroup(*[words(t, size=24).next_to(cells[4 * i], LEFT) for i, t in enumerate(tokens)])
        cols = VGroup(*[words(t, size=24).next_to(cells[j], UP) for j, t in enumerate(tokens)])
        self.play(FadeIn(cells), FadeIn(rows), FadeIn(cols))
        self.play(Write(nums))
        hl = SurroundingRectangle(VGroup(*cells[4:8]), color=ACCENT, buff=0.03, stroke_width=6)
        self.play(Create(hl))
        self.caption("Row 'vol': how much the token 'vol' draws from every other token.")
```

## 8. Pipeline or architecture diagram with data flow
Boxes and arrows, with a flash travelling along each arrow. This covers model
architectures, system papers and data pipelines.

```python
class P8_Pipeline(PaperScene):
    def construct(self):
        self.header("The method in one picture")
        names = ["Market data", "Feature map", "Neural net", "Hedge ratio"]
        boxes = VGroup(*[VGroup(RoundedRectangle(width=2.6, height=1.1, corner_radius=0.15, color=SERIES[i]),
                                words(n, size=24)) for i, n in enumerate(names)]).arrange(RIGHT, buff=0.7)
        arrows = VGroup(*[Arrow(boxes[i].get_right(), boxes[i + 1].get_left(), buff=0.08, color=MUTED)
                          for i in range(3)])
        self.play(LaggedStart(*[FadeIn(b, shift=0.2 * UP) for b in boxes], lag_ratio=0.25))
        self.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.25))
        for _ in range(2):
            self.play(LaggedStart(*[ShowPassingFlash(a.copy().set_color(ACCENT).set_stroke(width=8), time_width=0.6)
                                    for a in arrows], lag_ratio=0.4), run_time=1.6)
        self.caption("Data flows left to right; the network outputs the hedge directly.")
```

## 9. Algorithm step-through with a state readout
Keep the state (the pointers, the current value) as a live readout. Each step is one
`play` with a short caption.

```python
class P9_Algorithm(PaperScene):
    def construct(self):
        self.header("Binary search for the implied vol")
        vals = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40]
        cells = VGroup(*[VGroup(Square(1.0, color=MUTED), words(f"{v:.2f}", size=24)) for v in vals]).arrange(RIGHT, buff=0.08)
        target, lo, hi = 0.30, 0, len(vals) - 1
        ptr = Triangle(color=ACCENT, fill_opacity=1).scale(0.15).rotate(PI).next_to(cells[0], UP, buff=0.15)
        state = words(f"lo={lo}  hi={hi}", size=26, color=ACCENT).next_to(cells, DOWN, buff=0.6)
        self.play(FadeIn(cells), FadeIn(ptr), FadeIn(state))
        while lo <= hi:
            mid = (lo + hi) // 2
            new_state = words(f"lo={lo}  hi={hi}  mid={mid}  σ={vals[mid]:.2f}", size=26, color=ACCENT).move_to(state)
            self.play(ptr.animate.next_to(cells[mid], UP, buff=0.15), Transform(state, new_state))
            self.play(cells[mid][0].animate.set_stroke(ACCENT, width=6), run_time=0.4)
            if vals[mid] == target:
                break
            lo, hi = (mid + 1, hi) if vals[mid] < target else (lo, mid - 1)
        self.caption("Each step halves the bracket: 8 candidates take at most 4 looks.")
```

## 10. Optimisation: contours and iterates
Draw level sets as ellipses for a quadratic. The iterates come from running the actual
update rule.

```python
class P10_Descent(PaperScene):
    def construct(self):
        self.header("Gradient descent on an ill-conditioned bowl")
        ax = NumberPlane(x_range=[-4, 4], y_range=[-2.5, 2.5], x_length=9, y_length=5.6,
                         background_line_style={"stroke_opacity": 0.15}).shift(0.2 * UP)
        a, b = 1.0, 6.0                                    # f = a x^2 + b y^2
        rings = VGroup(*[Ellipse(width=2 * np.sqrt(c / a) * ax.x_length / 8, height=2 * np.sqrt(c / b) * ax.y_length / 5,
                                 color=MUTED, stroke_width=1.5).move_to(ax.c2p(0, 0)) for c in [0.5, 2, 4.5, 8, 12.5]])
        p, lr, pts = np.array([-3.6, 1.2]), 0.15, []
        for _ in range(12):
            pts.append(p.copy()); p = p - lr * np.array([2 * a * p[0], 2 * b * p[1]])
        path = VMobject(color=ACCENT, stroke_width=3).set_points_as_corners([ax.c2p(*q) for q in pts])
        dots = VGroup(*[Dot(ax.c2p(*q), radius=0.05, color=ACCENT) for q in pts])
        self.play(Create(ax), Create(rings))
        self.play(Create(path), LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=0.15), run_time=3)
        self.caption("Steep direction: the iterates zig-zag. Shallow direction: slow progress. This is what the paper fixes.")
```

## 11. Baseline versus the paper's method, side by side
Use two axes with identical ranges and reveal them in sync. Same data, same scale, so
that the comparison is honest.

```python
class P11_Compare(PaperScene):
    def construct(self):
        self.header("Classical vs rough: ATM skew term structure")
        taus = np.linspace(0.02, 2, 100)
        def mk(title, color, f):
            ax = Axes(x_range=[0, 2, 0.5], y_range=[0, 1.2, 0.4], x_length=5.2, y_length=3.4,
                      axis_config={"color": MUTED, "include_numbers": True, "font_size": 18})
            curve = polyline(ax, taus, f(taus), color=color, width=3)
            return VGroup(words(title, size=26, color=color).next_to(ax, UP), ax, curve)
        left = mk("Classical stoch. vol", C_BLUE, lambda t: 0.25 * np.ones_like(t) / np.maximum(t, 0.25))
        right = mk("Rough vol, H = 0.1", C_ORANGE, lambda t: 0.12 * t ** (0.1 - 0.5))
        VGroup(left, right).arrange(RIGHT, buff=1.0).shift(0.2 * UP)
        self.play(FadeIn(left[0]), FadeIn(right[0]), Create(left[1]), Create(right[1]))
        self.play(Create(left[2]), Create(right[2]), run_time=3)
        self.caption("Illustrative shapes. Rough vol gives a power-law skew ψ(τ) ∝ τ^(H−1/2), which explodes at short maturities.")
```

## 12. Gotchas
- **Colours.** Use the palette names (`INK`, `MUTED`, `ACCENT`, `C_BLUE` … `SERIES`), never
  `WHITE`, `YELLOW`, `GREY` or hex codes: videos are light by default and dark with
  `--theme dark`, and only the palette names work in both. The layout check flags
  anything with too little contrast.
- **Paper macros.** `\E`, `\p` and `\R` come from the paper's preamble. Call
  `add_macros(r"\newcommand{\E}{\mathbb{E}}")` once at the top of the file, or MathTex fails.
- **Splitting LaTeX.** Every `MathTex` part must be valid LaTeX on its own: never split inside
  `\frac{..}{..}` or `\left(...\right)`. If you need to colour a sub-term, use
  `substrings_to_isolate=[...]` and `set_color_by_tex`.
- **Text and maths.** Use `words()`/`Text` for prose and `math()`/`MathTex` for formulas.
  `Text` can't render LaTeX: in captions write Δ, σ and ≈ as Unicode.
- **Readable sizes.** At 480p, text below about 20 pt is unreadable. Use 24 pt or more for
  labels and 30 pt or more for anything the viewer must read.
- **Frame.** The frame is 14.2 × 8 units. Keep content inside the safe area (x within ±6.7,
  y from −2.55 to 3.45): the captions own the bottom strip. `fit_in_frame(mob)` pulls a
  group back inside.
- **Axes placement.** The x-axis sits at y = 0 when 0 is in `y_range`, otherwise at the
  bound nearest 0. With all-negative data (log-probabilities, log m) it sits at the
  **top**: put the axis label at its right end, and the numbers UP with
  `x_axis_config={"label_direction": UP}`.
- **Freezing redraws.** `always_redraw` objects keep updating. Call `.clear_updaters()`
  before moving, scaling or fading them, and before `takeaway()`.
- **Time evolution.** Use `rate_func=linear` when a curve is drawn along time; the default
  smooth easing makes time look like it speeds up and slows down.
- **Reproducibility.** Seed every RNG (`np.random.default_rng(seed)`) so a re-render gives the
  same picture the reader saw.
- **Speed.** Use `-ql` while iterating (a few seconds per scene). `always_redraw` with heavy
  numpy is fine at 15 fps; cache expensive per-frame work with `functools.lru_cache` on a
  rounded parameter. 3D (`ThreeDScene`) is slow, so use it only when the third dimension
  is the point.
- **Length.** One concept takes 30–75 s. If a scene needs more than about 8 captions, split
  it into two concepts.
