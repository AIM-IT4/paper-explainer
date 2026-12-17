"""Adam (arXiv:1412.6980), Algorithm 1 and Sec. 3: initialization bias correction."""
from paper_scene import *

B1, B2 = 0.9, 0.999   # the paper's default settings (Algorithm 1)


class C1_BiasCorrection(PaperScene):
    def construct(self):
        self.title_card("Why Adam corrects its averages", "initialization bias correction", ref="Algorithm 1, Sec. 3",
                        say="Adam keeps running averages of the gradient, then divides them by a strange-looking "
                            "factor. Here's why.")

        # ---- beat 1: the moving average starts at zero ---------------------------
        e = self.equation(r"m_t \leftarrow \beta_1 \cdot m_{t-1}", "+", r"(1 - \beta_1) \cdot g_t", size=44)
        e.to_edge(UP, buff=0.95)
        note = words("m₀ = 0,  β₁ = 0.9", size=26, color=MUTED).next_to(e, DOWN, buff=0.25).align_to(e, LEFT)
        self.play(Write(e), FadeIn(note))
        self.caption("m_t is a moving average of the gradients g_t, and it starts at m₀ = 0.",
                     say="In algorithm one, m t is a moving average of the gradients, and it starts at zero.")
        lab = self.explain_term(e[2], "only 10% of each new gradient gets in", width=20,
                                say="With beta one at zero point nine, only ten percent of each new gradient gets in.")
        self.play(FadeOut(lab))

        # ---- beat 2: so it lags toward zero ---------------------------------------
        T = 40
        rng = np.random.default_rng(3)
        g = 1.0 + 0.3 * rng.standard_normal(T)
        m = np.zeros(T + 1)
        for t in range(1, T + 1):
            m[t] = B1 * m[t - 1] + (1 - B1) * g[t - 1]
        ts = np.arange(1, T + 1)
        mhat = m[1:] / (1 - B1 ** ts)

        ax = Axes(x_range=[0, T, 10], y_range=[0, 1.6, 0.5], x_length=8.2, y_length=2.7,
                  axis_config={"color": MUTED, "include_numbers": True, "font_size": 20}).shift(0.85 * DOWN + 1.15 * LEFT)
        tlab = words("step t", size=22, color=MUTED).next_to(ax.x_axis, RIGHT, buff=0.15)
        truth = DashedLine(ax.c2p(0, 1), ax.c2p(T, 1), color=C_GREEN, stroke_width=3)
        gdots = VGroup(*[Dot(ax.c2p(t, v), radius=0.035, color=MUTED) for t, v in zip(ts, g)])
        key = legend([("gradients g_t", MUTED), ("true mean", C_GREEN), ("m_t", C_ORANGE), ("m̂_t (corrected)", C_BLUE)],
                     size=20).next_to(ax, RIGHT, buff=0.25).align_to(ax, UP)
        self.play(Create(ax), FadeIn(tlab), FadeIn(gdots), Create(truth), FadeIn(key[:2]))
        self.caption("Illustrative gradients: noisy, with true mean 1.",
                     say="Here are some noisy gradients whose true mean is one.")
        tt = ValueTracker(1)
        mline = always_redraw(lambda: polyline(ax, np.arange(0, int(tt.get_value()) + 1),
                                               m[:int(tt.get_value()) + 1], color=C_ORANGE, width=4))
        self.add(mline)
        self.play(FadeIn(key[2]))
        spoken = self.say("Watch m t. Because it starts at zero, it creeps up slowly. After one step it's only a "
                          "tenth of the gradient, and it takes about twenty steps to get within ten percent of the mean.")
        self.play(tt.animate.set_value(T), run_time=max(spoken, 5), rate_func=linear)
        mline.clear_updaters()
        self.caption("Started at zero, the average is biased toward zero: after one step it is only 0.1 × g₁.",
                     say="That's the initialization bias: the average is pulled toward zero.")

        # ---- beat 3: the correction -----------------------------------------------
        e2 = self.equation(r"\hat{m}_t \leftarrow m_t /", r"(1 - \beta_1^t)", size=44).move_to(e)
        self.play(FadeOut(note), TransformMatchingShapes(e, e2))
        lab = self.explain_term(e2[1], "weight collected so far: 0.1, 0.19, 0.27, …", width=26, direction=RIGHT,
                                say="One minus beta one to the t is the total weight the average has collected so "
                                    "far: zero point one, then zero point one nine, then zero point two seven.")
        self.play(FadeOut(lab))
        hat = polyline(ax, ts, mhat, color=C_BLUE, width=4)
        self.play(FadeIn(key[3]), Create(hat), run_time=2.5, rate_func=linear)
        self.caption("Dividing by it removes the bias: m̂_t centres on the true mean from step one, instead of lagging below it.",
                     say="Divide by it, and the bias is gone. The corrected average centres on the true mean from "
                         "the very first step, instead of lagging below it.")
        self.clear_stage()

        # ---- beat 4: why it matters for the step size -----------------------------
        upd = self.equation(r"\theta_t \leftarrow \theta_{t-1} - \alpha \cdot \hat{m}_t /",
                            r"(\sqrt{\hat{v}_t} + \epsilon)", size=40).to_edge(UP, buff=0.95)
        self.play(Write(upd))
        self.caption("The step divides by √v̂_t, the same correction applied to squared gradients, with β₂ = 0.999.",
                     say="The step also divides by the square root of v hat, the same correction applied to the "
                         "squared gradients, with beta two at zero point nine nine nine.")
        t_all = np.arange(1, 3001)
        ratio = (1 - B1 ** t_all) / np.sqrt(1 - B2 ** t_all)
        bx = Axes(x_range=[0, np.log10(3000), 1], y_range=[0, 7, 2], x_length=8.6, y_length=2.6,
                  axis_config={"color": MUTED, "font_size": 20},
                  y_axis_config={"include_numbers": True}).shift(0.95 * DOWN)
        bx.x_axis.add_labels({0: "1", 1: "10", 2: "100", 3: "1000"}, font_size=20)
        xl = words("step t (log scale)", size=22, color=MUTED).next_to(bx.x_axis, RIGHT, buff=0.15).shift(0.05 * UP)
        yl = words("uncorrected step ÷ corrected step", size=22, color=MUTED).next_to(bx, UP, buff=0.15).align_to(bx, LEFT)
        one = DashedLine(bx.c2p(0, 1), bx.c2p(np.log10(3000), 1), color=C_GREEN, stroke_width=3)
        curve = polyline(bx, np.log10(t_all), ratio, color=C_RED, width=4)
        k = int(ratio.argmax())
        peak = Dot(bx.c2p(np.log10(t_all[k]), ratio[k]), radius=0.07, color=C_RED)
        plab = words(f"{ratio[k]:.1f}×\nat t = {t_all[k]}", size=24, color=C_RED).next_to(peak, DOWN, buff=0.45)
        self.play(Create(bx), FadeIn(xl), FadeIn(yl), Create(one))
        spoken = self.say("Without either correction, how big would Adam's steps be? Here's the ratio, "
                          "using the paper's default settings.")
        self.play(Create(curve), run_time=max(spoken, 3), rate_func=linear)
        self.play(FadeIn(peak), FadeIn(plab))
        self.caption(f"Without correction, early steps would be up to {ratio[k]:.1f}× too large (β₁ = 0.9, β₂ = 0.999).",
                     say="Early on, the uncorrected steps would be up to six point six times too large. The paper "
                         "warns exactly this: initial steps that are much larger.")

        self.takeaway("Averages that start at zero are biased toward zero. Dividing by 1 − βᵗ removes the bias, "
                      "so Adam's first steps are the right size.",
                      say="The takeaway. Averages that start at zero are biased toward zero. Dividing by one minus "
                          "beta to the t removes that bias, so Adam's first steps are the right size.")
