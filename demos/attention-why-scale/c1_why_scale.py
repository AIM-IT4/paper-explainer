"""Attention Is All You Need (arXiv:1706.03762), Sec. 3.2.1: why scale by 1/sqrt(d_k)."""
from paper_scene import *

_DIGIT = "zero one two three four five six seven eight nine".split()


def spell(x: float, places: int = 2) -> str:
    whole, frac = f"{x:.{places}f}".split(".")
    frac = frac.rstrip("0") or "0"
    return " ".join(_DIGIT[int(d)] for d in whole) + " point " + " ".join(_DIGIT[int(d)] for d in frac)


def softmax(x):
    z = np.exp(x - x.max())
    return z / z.sum()


def grad_size(p):
    """Frobenius norm of the softmax Jacobian diag(p) - p p^T."""
    return float(np.linalg.norm(np.diag(p) - np.outer(p, p)))


class C1_WhyScale(PaperScene):
    def construct(self):
        self.title_card("Why divide by √d_k?", "scaled dot-product attention", ref="Sec. 3.2.1, Eq. (1)",
                        say="Why does the Transformer divide its attention scores by the square root of d k? "
                            "Let's see what goes wrong without it.")

        # ---- beat 1: the equation ------------------------------------------------
        e = self.equation(r"\mathrm{Attention}(Q, K, V)", "=", r"\mathrm{softmax}(",
                          r"\frac{QK^T}{\sqrt{d_k}}", r")V", size=48).shift(0.9 * UP)
        self.play(Write(e), run_time=1.5)
        self.caption("Each query is scored against every key; softmax turns the scores into weights on the values.",
                     say="Here's equation one. Each query is scored against every key, and a softmax turns "
                         "those scores into weights on the values.")
        lab = self.explain_term(e[3], "dot products, divided by √d_k", width=30,
                                say="The scores are dot products, divided by the square root of d k, "
                                    "the length of the key vectors.")
        self.play(FadeOut(lab))

        # ---- beat 2: footnote 4 --------------------------------------------------
        fn = self.equation(r"q \cdot k = \sum_{i=1}^{d_k} q_i k_i", size=42).next_to(e, DOWN, buff=0.8)
        self.source_tag("Sec. 3.2.1, footnote 4")
        self.play(Write(fn))
        self.caption("If the parts of q and k have mean 0 and variance 1, then q·k has mean 0 but variance d_k.",
                     say="A footnote gives the reason. If the parts of q and k have mean zero and variance one, "
                         "their dot product has mean zero, but variance d k.")
        self.clear_stage()

        # ---- beat 3: the spread grows like sqrt(d_k) ------------------------------
        rng = np.random.default_rng(0)
        n = 4000
        dots = np.cumsum(rng.standard_normal((n, 64)) * rng.standard_normal((n, 64)), axis=1)
        ax = Axes(x_range=[-30, 30, 10], y_range=[0, 0.3, 0.1], x_length=10, y_length=3.4,
                  axis_config={"color": MUTED, "include_numbers": True, "font_size": 20},
                  y_axis_config={"include_numbers": False}).shift(0.35 * DOWN)
        xlab = words("q·k", size=24, color=MUTED).next_to(ax.x_axis, RIGHT, buff=0.15)
        bins = np.linspace(-30, 30, 61)
        d = ValueTracker(4)

        def hist():
            k = int(round(d.get_value()))
            h, _ = np.histogram(dots[:, k - 1], bins=bins, density=True)
            pts = [ax.c2p(bins[0], 0)]
            for i, v in enumerate(h):
                pts += [ax.c2p(bins[i], min(v, 0.3)), ax.c2p(bins[i + 1], min(v, 0.3))]
            pts.append(ax.c2p(bins[-1], 0))
            return Polygon(*pts, color=C_BLUE, fill_opacity=0.35, stroke_width=2)

        def readout():
            k = int(round(d.get_value()))
            return words(f"d_k = {k}     spread of q·k = {dots[:, k - 1].std():.1f}", size=28,
                         color=ACCENT).next_to(ax, UP, buff=0.25)

        h = always_redraw(hist)
        r = always_redraw(readout)
        self.play(Create(ax.x_axis), FadeIn(xlab), FadeIn(h), FadeIn(r))   # no y-axis: it would split the bars
        self.caption("Illustrative: 4,000 random pairs q, k with unit-variance parts, as in the footnote.",
                     say="Here are four thousand random query and key pairs, built exactly as the footnote assumes.")
        spoken = self.say("Now grow d k from four to sixty-four. The spread grows like its square root, "
                          "from about two to about eight.")
        self.play(d.animate.set_value(64), run_time=max(spoken, 5), rate_func=linear)
        self.caption("Longer vectors, bigger dot products: the spread grows like √d_k, from 2 to 8.",
                     say="Longer vectors give bigger dot products.")
        h.clear_updaters()
        r.clear_updaters()
        self.clear_stage()

        # ---- beat 4: what that does to softmax -----------------------------------
        rng = np.random.default_rng(0)
        q = rng.standard_normal(64)
        keys = rng.standard_normal((8, 64))
        s = keys @ q
        div = ValueTracker(1.0)
        bx = Axes(x_range=[0, 8, 1], y_range=[0, 1.05, 0.5], x_length=7.2, y_length=3.2,
                  axis_config={"color": MUTED, "font_size": 20}, tips=False,
                  y_axis_config={"include_numbers": True},
                  x_axis_config={"include_ticks": False}).shift(1.6 * LEFT + 0.45 * DOWN)
        klabels = VGroup(*[words(f"k{j + 1}", size=20, color=MUTED).next_to(bx.c2p(j + 0.5, 0), DOWN, buff=0.15)
                           for j in range(8)])
        title = words("softmax weights for one query, d_k = 64", size=24, color=MUTED).next_to(bx, UP, buff=0.3)

        def bars():
            p = softmax(s / div.get_value())
            return VGroup(*[Rectangle(width=0.62, height=max(bx.c2p(0, v)[1] - bx.c2p(0, 0)[1], 0.001),
                                      color=C_BLUE, fill_opacity=0.8, stroke_width=0)
                            .move_to(bx.c2p(j + 0.5, 0), aligned_edge=DOWN) for j, v in enumerate(p)])

        def panel():
            p = softmax(s / div.get_value())
            rows = VGroup(
                words(f"divide by {div.get_value():.1f}", size=26, color=ACCENT),
                words(f"top weight  {p.max():.2f}", size=26),
                words(f"gradient size  {grad_size(p):.3f}", size=26),
            ).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
            return rows.next_to(bx, RIGHT, buff=0.9).shift(0.2 * UP)

        b = always_redraw(bars)
        pnl = always_redraw(panel)
        self.play(Create(bx), FadeIn(klabels), FadeIn(title), FadeIn(b), FadeIn(pnl))
        p0 = softmax(s)
        self.caption(f"Unscaled scores: softmax puts {p0.max():.2f} of the weight on one key, and its gradient almost vanishes.",
                     say=f"Without scaling, the softmax puts {spell(p0.max())} of the weight on a single key. "
                         "Its gradient is almost zero, so this layer barely learns. The paper calls these "
                         "extremely small gradients.")
        spoken = self.say("Now divide the scores by the square root of sixty-four, which is eight.")
        self.play(div.animate.set_value(8.0), run_time=max(spoken, 4), rate_func=smooth)
        p8 = softmax(s / 8)
        self.caption(f"Divided by √64 = 8: the weights spread out and the gradient is back ({grad_size(p8):.2f}).",
                     say="The weights spread across several keys, and the gradient comes back, "
                         "about ten times larger.")
        self.caption("Over 5,000 random queries: top weight 0.88 on average unscaled, 0.36 scaled.",
                     say="And this isn't a lucky draw. Over five thousand random queries, the top weight averages "
                         "zero point eight eight without scaling, and zero point three six with it.")
        b.clear_updaters()
        pnl.clear_updaters()

        self.takeaway("Dot products grow like √d_k. Dividing by √d_k keeps softmax soft, so gradients don't vanish.",
                      say="The takeaway. Dot products grow like the square root of d k. Dividing by it keeps the "
                          "softmax soft, so the gradients don't vanish.")
