"""Volatility is rough (Gatheral, Jaisson, Rosenbaum 2014), concepts 1 and 2."""
from functools import lru_cache

from paper_scene import *

add_macros(r"\newcommand{\E}{\mathbb{E}}")  # the paper's own macro (paper.tex line 40)


# ---------------------------------------------------------------- simulation
N_PTS = 250
T_GRID = np.linspace(1 / N_PTS, 1.0, N_PTS)


def _pick_seed() -> np.ndarray:
    """A fixed shock vector whose paths stay on screen for every H we show."""
    for seed in range(100):
        z = np.random.default_rng(seed).standard_normal(N_PTS)
        if all(np.abs(fbm_path(h, z)).max() < 2.3 for h in (0.1, 0.3, 0.5, 0.7, 0.85)):
            return z
    return np.random.default_rng(0).standard_normal(N_PTS)


def fbm_path(h: float, z: np.ndarray) -> np.ndarray:
    """Exact fBm on T_GRID via Cholesky: Cov = (t^2H + s^2H - |t-s|^2H) / 2."""
    t, s = np.meshgrid(T_GRID, T_GRID, indexing="ij")
    cov = 0.5 * (t ** (2 * h) + s ** (2 * h) - np.abs(t - s) ** (2 * h))
    return np.linalg.cholesky(cov + 1e-12 * np.eye(N_PTS)) @ z


Z = None


@lru_cache(maxsize=512)
def path_for(h_rounded: float) -> tuple:
    global Z
    if Z is None:
        Z = _pick_seed()
    return tuple(fbm_path(h_rounded, Z))


def fgn(n: int, h: float, rng) -> np.ndarray:
    """Fractional Gaussian noise (unit variance) by circulant embedding (Davies-Harte)."""
    k = np.arange(n + 1)
    gamma = 0.5 * ((k + 1) ** (2 * h) - 2 * k ** (2 * h) + np.abs(k - 1) ** (2 * h))
    c = np.concatenate([gamma, gamma[-2:0:-1]])
    lam = np.clip(np.fft.fft(c).real, 0, None)
    w = rng.standard_normal(len(c)) + 1j * rng.standard_normal(len(c))
    return np.fft.fft(np.sqrt(lam / len(c)) * w).real[:n]


_DIGIT = "zero one two three four five six seven eight nine".split()


def spell(x: float, places: int = 3) -> str:
    """0.12 -> 'zero point one two' (trailing zeros dropped), so every voice reads it the same way."""
    whole, frac = f"{x:.{places}f}".split(".")
    frac = frac.rstrip("0") or "0"
    return " ".join(_DIGIT[int(d)] for d in whole) + " point " + " ".join(_DIGIT[int(d)] for d in frac)


# ---------------------------------------------------------------- concept 1
class C1_Roughness(PaperScene):
    def construct(self):
        self.title_card("1 · What 'rough' means", "fractional Brownian motion and its Hurst exponent H",
                        ref="Sec. 1.2, Eq. (1)",
                        say="Part one. What does it actually mean for volatility to be rough? To answer that, we need fractional Brownian motion, and its Hurst exponent, H.")

        ax = Axes(x_range=[0, 1.06, 0.25], y_range=[-2.5, 2.5, 1], x_length=10, y_length=4.4,
                  axis_config={"color": MUTED, "include_ticks": False}).shift(0.35 * UP)
        xl = words("time", size=22, color=MUTED).next_to(ax.x_axis, RIGHT, buff=0.15)
        H = ValueTracker(0.5)
        curve = always_redraw(lambda: polyline(ax, T_GRID, path_for(round(H.get_value(), 3)), color=C_BLUE, width=2.5))
        h_label = always_redraw(lambda: VGroup(
            math("H", "=", size=40, color=ACCENT),
            DecimalNumber(H.get_value(), num_decimal_places=2, font_size=40, color=ACCENT),
        ).arrange(RIGHT, buff=0.15).next_to(ax, UP, buff=0.1).align_to(ax, RIGHT))

        self.play(Create(ax), FadeIn(xl))
        self.play(Create(curve), FadeIn(h_label), run_time=2.5, rate_func=linear)
        self.caption("Brownian motion, the textbook model for noise, has Hurst exponent H = 1/2.",
                     say="Start with ordinary Brownian motion, the textbook model for noise. Its Hurst exponent is exactly one half.")

        self.play(H.animate.set_value(0.85), run_time=3)
        self.caption("Same random shocks, higher H: moves persist, so the path is smoother and trends.",
                     say="Now keep the same random shocks, but raise H. Moves tend to persist, so the path gets smoother, and it trends.")

        self.play(H.animate.set_value(0.12), run_time=4)
        self.caption("Lower H: moves reverse quickly and the path is jagged at every zoom level. That is 'rough'.",
                     say="Push H the other way, well below a half, and moves reverse almost immediately. The path is jagged at every zoom level. That's what we mean by rough.")
        self.caption("The paper's claim: log-volatility behaves like this, with H close to 0.1.",
                     say="And here's the paper's big claim: log-volatility looks like this, with H close to zero point one.")

        plot = VGroup(ax, xl, curve, h_label)
        curve.clear_updaters()
        h_label.clear_updaters()
        self.play(plot.animate.scale(0.55).to_edge(UP, buff=0.7), run_time=0.8)

        e = self.equation(r"\E\big[\,|W^H_{t+\Delta}-W^H_t|^q\,\big]", "=", "K_q", r"\Delta^{qH}", size=46)
        e.next_to(plot, DOWN, buff=0.5)
        self.play(Write(e), run_time=1.5)
        self.caption("Eq. (1) makes it precise. Average the q-th power of a move over a time gap Δ ...",
                     say="Equation one makes this precise. Take the q-th power of a move over a time gap, delta, and average it.")
        g1 = self.explain_term(e[0], "typical size of a move over a gap Δ",
                               say="This side is the typical size of a move over a gap of delta.")
        self.play(FadeOut(g1))
        g2 = self.explain_term(e[3], "shrinks like Δ^(qH): slowly when H is small",
                               say="And it shrinks like delta to the power q times H. So when H is small, it shrinks slowly.")
        self.caption("Small H: even very short gaps carry big moves. Roughness is how slowly moves shrink as Δ → 0.",
                     say="So with a small H, even very short gaps carry big moves. Roughness is simply how slowly moves shrink as the gap goes to zero.")
        self.play(FadeOut(g2))

        self.takeaway("H measures roughness. Brownian motion has H = 1/2; the paper finds log-volatility has H ≈ 0.1.",
                      say="The takeaway: H measures roughness. Brownian motion has H equal to one half. The paper finds that log-volatility has H of about zero point one.")


# ---------------------------------------------------------------- concept 2
H_TRUE = 0.125            # illustrative: the paper's DAX estimate
NU = 0.3
DELTAS = np.array([1, 2, 3, 5, 8, 13, 20, 30, 45])
QS = [0.5, 1.0, 2.0, 3.0]


def simulated_logvol(n: int = 4096) -> np.ndarray:
    rng = np.random.default_rng(11)
    return NU * np.concatenate([[0.0], np.cumsum(fgn(n, H_TRUE, rng))])


def m_q_delta(x: np.ndarray, q: float, d: int) -> float:
    """m(q, Δ) averaged over all starting offsets, as in Sec. 2.1."""
    vals = [np.mean(np.abs(np.diff(x[s::d])) ** q) for s in range(d)]
    return float(np.mean(vals))


class C2_MeasuringH(PaperScene):
    def construct(self):
        self.title_card("2 · Measuring H from data", "the scaling of m(q, Δ)", ref="Sec. 2.1–2.2",
                        say="Part two. So how do we actually measure H from data? It comes down to how one quantity, m of q and delta, scales.")

        x = simulated_logvol()
        days = np.arange(len(x))
        show = slice(0, 400)
        ax = Axes(x_range=[0, 400, 100], y_range=[x[show].min() - 0.1, x[show].max() + 0.1, 0.5],
                  x_length=10.5, y_length=2.6, axis_config={"color": MUTED, "include_ticks": False}).shift(1.5 * UP)
        lab = words("simulated daily log-volatility, H = 0.125", size=22, color=MUTED).next_to(ax, UP, buff=0.1)
        path = polyline(ax, days[show], x[show], color=C_BLUE, width=2)
        self.play(Create(ax), FadeIn(lab))
        self.play(Create(path), run_time=2.5, rate_func=linear)
        self.caption("Illustrative data: a simulated path with H = 0.125, the value the paper estimates for the DAX.",
                     say="Here is some illustrative data: a simulated path with H equal to zero point one two five, the value the paper estimates for the DAX.")

        e = self.equation(r"m(q,\Delta)", "=", r"\frac{1}{N}\sum_{k=1}^N", r"\big|\log\sigma_{k\Delta}-\log\sigma_{(k-1)\Delta}\big|^q", size=40)
        e.next_to(ax, DOWN, buff=0.45)
        self.play(Write(e), run_time=1.5)
        g = self.explain_term(e[3], "size of the move between days Δ apart, to the power q",
                              say="This term is the size of the move between two days that are delta apart, raised to the power q.")
        self.play(FadeOut(g))

        D = ValueTracker(1)
        t0 = 120

        def bracket():
            d = int(round(D.get_value()))
            p1, p2 = ax.c2p(t0, x[t0]), ax.c2p(t0 + d, x[t0 + d])
            corner = np.array([p2[0], p1[1], 0])
            return VGroup(Dot(p1, color=ACCENT, radius=0.06), Dot(p2, color=ACCENT, radius=0.06),
                          DashedLine(p1, corner, color=ACCENT, stroke_width=2),
                          Line(corner, p2, color=C_ORANGE, stroke_width=5))

        br = always_redraw(bracket)
        d_label = always_redraw(lambda: VGroup(math(r"\Delta", "=", size=34, color=ACCENT),
                                               Integer(int(round(D.get_value())), font_size=34, color=ACCENT))
                                .arrange(RIGHT, buff=0.12).next_to(ax, UP, buff=0.1).align_to(ax, RIGHT))
        self.play(FadeIn(br), FadeIn(d_label))
        self.play(D.animate.set_value(60), run_time=4, rate_func=linear)
        self.caption("Widen the gap Δ and record the average move. Then repeat for several powers q.",
                     say="Now widen the gap, delta, and record the average move each time. Then do the same for several values of q.")
        br.clear_updaters()
        d_label.clear_updaters()
        self.clear_stage()

        # log-log regression for each q (all values < 0, so the x-axis sits on top)
        logd = np.log(DELTAS)
        lax = Axes(x_range=[0, 4, 1], y_range=[-4.5, 0, 1], x_length=5.6, y_length=4.4,
                   axis_config={"color": MUTED, "include_numbers": True, "font_size": 20},
                   x_axis_config={"label_direction": UP}).move_to(2.9 * LEFT + 0.35 * UP)
        lx = math(r"\log\Delta", size=28, color=MUTED).next_to(lax.x_axis, RIGHT, buff=0.2)
        ly = math(r"\log m(q,\Delta)", size=28, color=MUTED).rotate(PI / 2).next_to(lax.y_axis, LEFT, buff=0.45)
        self.play(Create(lax), FadeIn(lx), FadeIn(ly))
        zetas, rows = [], VGroup()
        for i, q in enumerate(QS):
            logm = np.log([m_q_delta(x, q, int(d)) for d in DELTAS])
            slope, icpt = np.polyfit(logd, logm, 1)
            zetas.append(slope)
            c = SERIES[i]
            dots = VGroup(*[Dot(lax.c2p(a, b), radius=0.05, color=c) for a, b in zip(logd, logm)])
            fit = lax.plot(lambda u, s=slope, b=icpt: s * u + b, x_range=[0, 4], color=c, stroke_width=2)
            row = VGroup(math(f"q={q:g}", size=28, color=c), math(r"\zeta_q", "=", f"{slope:.3f}", size=28, color=c)).arrange(RIGHT, buff=0.3)
            rows.add(row)
            self.play(LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=0.08), run_time=0.8)
            self.play(Create(fit), run_time=0.5)
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.18).move_to(3.6 * RIGHT + 2.2 * UP)
        self.play(LaggedStart(*[FadeIn(r) for r in rows], lag_ratio=0.2))
        self.caption("On log-log axes each q gives a straight line. Its slope ζ_q is the scaling exponent.",
                     say="On log-log axes, each q gives a straight line. Its slope, zeta q, is called the scaling exponent.")

        # zeta_q vs q
        h_hat = float(np.polyfit(QS, zetas, 1)[0])
        zax = Axes(x_range=[0, 3.5, 1], y_range=[0, 0.45, 0.2], x_length=3.6, y_length=1.8,
                   axis_config={"color": MUTED, "include_numbers": True, "font_size": 18}).move_to(3.7 * RIGHT + 0.05 * DOWN)
        zx = math("q", size=24, color=MUTED).next_to(zax.x_axis, RIGHT, buff=0.15)
        zy = math(r"\zeta_q", size=24, color=MUTED).next_to(zax.y_axis, UP, buff=0.1)
        zdots = VGroup(*[Dot(zax.c2p(q, z), radius=0.06, color=SERIES[i]) for i, (q, z) in enumerate(zip(QS, zetas))])
        zline = zax.plot(lambda q: h_hat * q, x_range=[0, 3.3], color=ACCENT, stroke_width=3)
        self.play(Create(zax), FadeIn(zx), FadeIn(zy), FadeIn(zdots))
        self.play(Create(zline))
        res = math(r"\zeta_q \approx q\,\hat H,\quad \hat H=" + f"{h_hat:.3f}", size=30, color=ACCENT).next_to(zax, DOWN, buff=0.35)
        self.play(Write(res))
        self.caption(f"The slopes line up: ζ_q ≈ q·H. The fitted line recovers H = {h_hat:.3f} (true value 0.125).",
                     say=f"And the slopes line up: zeta q is roughly q times H. The fitted line recovers H equal to {spell(h_hat)}, against a true value of zero point one two five.")
        self.caption("On real data the paper gets H ≈ 0.125 for the DAX and 0.082 for the Bund.", wait=3.5,
                     say="On real market data, the paper gets H of about zero point one two five for the Dax index, and zero point zero eight two for the Bund.")

        self.takeaway("Regress log m(q,Δ) on log Δ: the slope is qH. Real volatility gives H ≈ 0.1, rougher than Brownian motion.",
                      say="The takeaway: regress the log of m on the log of delta, and the slope is q times H. Real volatility gives H of about zero point one, far rougher than Brownian motion.")
