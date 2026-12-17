# Why divide by √d<sub>k</sub>?

**Paper:** Vaswani et al., *Attention Is All You Need*, 2017 ([arXiv:1706.03762](https://arxiv.org/abs/1706.03762)),
Sec. 3.2.1, Eq. (1) and footnote 4.

![preview](preview.gif)

▶ [Watch the full video](attention-why-scale.mp4?raw=true) (1:36, narrated) · Scene source: [`c1_why_scale.py`](c1_why_scale.py)

## What it shows

1. **The equation.** Attention(Q, K, V) = softmax(QK<sup>T</sup> / √d<sub>k</sub>) V, with the
   scaled term called out.
2. **Footnote 4.** If the parts of q and k have mean 0 and variance 1, then q · k has mean 0 and
   variance d<sub>k</sub>. A histogram of 4,000 random dot products widens as d<sub>k</sub> grows
   from 4 to 64. The spread goes from 2.0 to 8.1, close to √d<sub>k</sub>.
3. **What that does to softmax.** For one query against 8 keys at d<sub>k</sub> = 64, the divisor
   slides from 1 to 8. Unscaled, softmax puts 0.98 of the weight on one key, and the size of its
   gradient (Frobenius norm of the softmax Jacobian) is 0.035. Divided by 8, the top weight is 0.35
   and the gradient is back to 0.37.
4. **Not a lucky draw.** Over 5,000 random queries the top weight averages 0.88 unscaled and 0.36
   scaled.
5. **Takeaway.** Dot products grow like √d<sub>k</sub>. Dividing by √d<sub>k</sub> keeps the softmax
   soft, so gradients don't vanish.

All numbers are computed in the scene from seeded random draws, so a re-render gives the same video.

## Try it

> "Explain why attention divides by √d_k in arXiv 1706.03762"
