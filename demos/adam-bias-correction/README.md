# Why Adam corrects its averages

**Paper:** Kingma &amp; Ba, *Adam: A Method for Stochastic Optimization*, 2014
([arXiv:1412.6980](https://arxiv.org/abs/1412.6980)), Algorithm 1 and Sec. 3.

![preview](preview.gif)

▶ [Watch the full video](adam-bias-correction.mp4?raw=true) (1:47, narrated) · Scene source: [`c1_bias_correction.py`](c1_bias_correction.py)

## What it shows

1. **The update.** m<sub>t</sub> ← β<sub>1</sub> · m<sub>t−1</sub> + (1 − β<sub>1</sub>) · g<sub>t</sub>,
   starting from m<sub>0</sub> = 0 with β<sub>1</sub> = 0.9. Only 10% of each new gradient gets in.
2. **The bias.** On 40 noisy gradients with true mean 1, the raw average m<sub>t</sub> starts at
   0.1 × g<sub>1</sub> and creeps up, lagging well below the true mean.
3. **The correction.** m̂<sub>t</sub> = m<sub>t</sub> / (1 − β<sub>1</sub><sup>t</sup>). The weight
   collected so far is 0.1, 0.19, 0.27, … and dividing by it centres m̂<sub>t</sub> on the true
   mean from step one.
4. **Why it matters for the step.** The step is α · m̂<sub>t</sub> / (√v̂<sub>t</sub> + ε), and v̂ gets
   the same correction with β<sub>2</sub> = 0.999. Without either correction, the step is
   (1 − β<sub>1</sub><sup>t</sup>) / √(1 − β<sub>2</sub><sup>t</sup>) times the corrected one (ignoring ε).
   That ratio starts at 3.2 and peaks at 6.6 at t = 12, and only fades after
   thousands of steps.
5. **Takeaway.** Averages that start at zero are biased toward zero. Dividing by 1 − β<sup>t</sup>
   removes the bias, so Adam's first steps are the right size.

The gradients are seeded random draws, so a re-render gives the same video.

## Try it

> "Walk me through the bias correction in the Adam paper, arXiv 1412.6980"
