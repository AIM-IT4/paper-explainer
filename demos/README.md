# Demos

Lessons made with the skill. Each folder holds the scene source, the narrated video (720p,
Phonon voice "Miles", light theme) and a short preview GIF.

| Demo | Paper | What it shows | Length |
|---|---|---|---|
| [attention-why-scale](attention-why-scale/) | Vaswani et al., *Attention Is All You Need* ([1706.03762](https://arxiv.org/abs/1706.03762)) | Why scores are divided by √d<sub>k</sub> before the softmax | 1:36 |
| [adam-bias-correction](adam-bias-correction/) | Kingma &amp; Ba, *Adam* ([1412.6980](https://arxiv.org/abs/1412.6980)) | Why Adam divides its moving averages by 1 − β<sup>t</sup> | 1:47 |
| [volatility-is-rough](volatility-is-rough/) | Gatheral, Jaisson &amp; Rosenbaum, *Volatility is rough* ([1410.3394](https://arxiv.org/abs/1410.3394)) | What the Hurst exponent means, and how the paper estimates it | 3:08 |

## Re-render a demo

With the skill's environment installed (`check_setup.py --install`), run from the repo root:

```bash
python3 skills/paper-explainer/scripts/render.py demos/adam-bias-correction/c1_bias_correction.py --quality m
```

The video lands in `renders/` next to the scene file, with a QA contact sheet beside it.
Add `--theme dark` or `--voice phonon:Harper` to try a variation.

## Add a demo

Demos are the best way to show what the skill can do, and new ones are very welcome.

1. Ask the skill to explain one idea from a paper you know well. Check every number and
   equation against the paper.
2. Make a folder `demos/<short-slug>/` with:
   - the scene file (`.py`, built on `PaperScene`)
   - the narrated video, rendered with `--quality m` (720p). Keep it under 10 MB.
   - `preview.gif`: 10–12 s of the most telling moment, 640 px wide, 10 fps, under 400 kB:
     ```bash
     ffmpeg -ss START -t 10.5 -i video.mp4 -vf "fps=10,scale=640:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" preview.gif
     ```
   - a `README.md` following the ones here: paper link, what the video shows, the numbers on
     screen and where they come from.
3. Add a row to the table above and open a pull request.
