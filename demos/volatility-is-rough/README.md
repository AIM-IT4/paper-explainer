# Volatility is rough

**Paper:** Gatheral, Jaisson &amp; Rosenbaum, *Volatility is rough*, 2014
([arXiv:1410.3394](https://arxiv.org/abs/1410.3394)), Sec. 1–2.

![preview](preview.gif)

▶ [Watch the full video](volatility-is-rough.mp4?raw=true) (3:08, narrated, two concepts) ·
Scene source: [`c1_c2_rough.py`](c1_c2_rough.py)

## What it shows

**Concept 1: what "rough" means.**
One fixed set of random shocks drives a fractional Brownian motion while the Hurst exponent H
changes. H = 1/2 is ordinary Brownian motion. Higher H makes moves persist, so the path trends.
Lower H makes moves reverse quickly, so the path is jagged at every zoom level. The paper's
claim is that log-volatility behaves like H close to 0.1. Eq. (1) makes "rough" precise: the
average q-th power of a move over a gap Δ scales like Δ<sup>qH</sup>.

**Concept 2: measuring H from data.**
On a simulated path with H = 0.125, the scene widens the gap Δ, records m(q, Δ) for several
powers q, and plots log m against log Δ. Each q gives a straight line with slope ζ<sub>q</sub> ≈ qH,
and the fit recovers H. The paper does the same on real volatility data and finds H of
about 0.1.

The scene uses the paper's own macros and equations from its LaTeX source.

## Try it

> "Explain arXiv 1410.3394"
