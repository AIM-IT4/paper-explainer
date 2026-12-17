# Teaching guide

## Contents
1. The concept card (one per turn)
2. Decoding an equation
3. Check questions that test understanding
4. Building the route
5. Emphasis by paper type
6. Critique: claims against evidence
7. Cheat-sheet template

---

## 1. The concept card
Use this format for each concept turn. It is short on purpose: one concept, about two
minutes to read, plus the video.

```
### Stop 2/6 · Measuring H from data   (Sec. 2.1–2.2)

**The question:** how do you measure roughness from a price series?

**Intuition.** Look at how much log-volatility moves over 1 day, 2 days, … 50 days.
For a rough process, moves shrink only slowly as the gap gets shorter. The rate at which
they shrink is H. *(Analogy: a coastline's measured length depends on your ruler; the
roughness exponent says how.)*

🎬 [video: c2_measuring_h.mp4, 70 s]

**The paper's maths:** the empirical moment (Sec. 2.1)
  m(q,Δ) = (1/N) Σ |log σ_{kΔ} − log σ_{(k−1)Δ}|^q
| symbol | meaning | typical value |
|---|---|---|
| Δ | gap between observations | 1–50 days |
| q | which moment | 0.5, 1, 1.5, 2, 3 |
| ζ_q | slope of log m vs log Δ | ≈ qH |
The step that matters: if log m is linear in log Δ with slope qH for *every* q, one
number, H, describes the roughness at all scales.

**Worked example** (simulated, H = 0.125): the slopes come out at 0.061, 0.120, 0.240 and
0.360 for q = 0.5, 1, 2, 3. Regressing those on q gives Ĥ = 0.120.

**Check:** if volatility were Brownian, what slope would you expect for q = 2?

next · deeper · another angle · show code · ask anything
```

Notes:
- Start with the question. It tells the reader why this stop exists.
- An analogy is a guide, not a proof: label it, and say where it breaks if it could
  mislead.
- Put the paper's notation after the intuition, never before it. Readers can't learn a
  symbol for something they can't yet picture.

## 2. Decoding an equation
1. **Read it aloud in words.** Translate one term at a time. For example, "the average
   size of a move over a gap Δ, to the power q, grows like Δ to the qH".
2. **Symbol table.** Give each symbol's meaning, units or typical value, and where in the
   paper it's defined.
3. **The load-bearing term.** Point to the one term that carries the idea, and say what
   would change without it.
4. **Limiting cases.** Show that it reduces to something familiar (H = 1/2 gives Brownian
   motion; zero volatility gives the forward), and what happens at the extremes.
5. **Dimension and sanity check.** Do the units match? Does it give a sensible number
   for typical inputs?
6. **Where it comes from.** Give the derivation only if the reader's goal needs it
   (replicating or critiquing). Otherwise one sentence: "it follows from self-similarity,
   Sec. 1.2".

## 3. Check questions that test understanding
Good check questions make the reader *use* the idea. Types:
- **Predict:** "If H rose from 0.1 to 0.4, would short-dated skew get steeper or flatter?"
- **Transfer:** "Would the same estimator work on intraday data? What changes?"
- **Spot the assumption:** "What must be true about the increments for m(q,Δ) to estimate
  a moment?" (They must be stationary.)
- **Explain to a colleague:** "In two sentences, why does a small H imply roughness?"
- **Find the error:** give a slightly wrong statement and ask what's wrong.

Avoid recall questions ("what is ζ_q?") and yes/no questions. Ask one per stop, then
wait. When grading, name what was right first, then the gap, then the fix.

## 4. Building the route
1. List every concept the main result depends on: definitions, tools, assumptions,
   the key lemma.
2. Draw the dependencies and teach in topological order.
3. Merge trivial concepts and split heavy ones. Aim for 5–8 stops, each about 5 minutes.
4. Mark 🎬 on the stops where motion or change explains the idea (usually 3–5 of them).
5. The last stop is the main result, shown against the evidence: the table, figure or
   theorem that supports it.

## 5. Emphasis by paper type
| Type | Spend time on | Animate |
|---|---|---|
| Empirical (finance, econ) | the data, the estimator, robustness, what's identified | the estimator at work, before/after charts |
| Model / theory | assumptions, the key object, the main theorem's intuition | parameter sweeps, limiting cases, derivations |
| Methods (ML, numerical) | the problem with the baseline, the new step, the cost | data flow, iterations, convergence against the baseline |
| Systems | the bottleneck, the design choice, the trade-off | pipelines, queueing, before/after latency |

## 6. Critique: claims against evidence
Keep it fair and specific. Use a small table:

| Claim | Evidence in the paper | Strength | Caveat |
|---|---|---|---|
| Log-vol has H ≈ 0.1 | m(q,Δ) scaling on DAX, Bund, S&P, … | strong, many assets | daily proxies of spot vol add smoothing (see the appendix on smoothing) |

Things to check:
- sample size and period
- in-sample against out-of-sample
- whether the baselines are strong and fairly tuned
- which assumptions do the real work
- data snooping and multiple testing
- whether the result survives the authors' own robustness checks
- what the paper does *not* show

End with "what would change my mind". Keep your opinions labelled as yours.

## 7. Cheat-sheet template
```
# <Paper title>: cheat sheet
**Idea:** ...
**Main result:** ... (Table/Fig/Thm n; conditions: ...)
**Key equations:** (1) ..., (5) ...
**Concepts:**
1. <concept>: <one line>
...
**Assumptions that matter:** ...
**Limits / open questions:** ...
**Read next:** ...
```
