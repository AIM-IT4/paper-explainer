# Security policy

## Reporting a vulnerability

Please don't open a public issue. Use **Security → Report a vulnerability** on this repository
to send a private report. You'll get a reply within a few days, and credit in the fix's release
notes if you'd like.

## What to keep in mind

- `fetch_paper.py` downloads paper sources from arXiv or a URL you give it and unpacks them. It
  skips links, devices and paths that leave the target folder.
- Lessons work by Claude writing and running Python (Manim scenes) on your machine. As with any
  agent that runs code, review what it runs if the paper or prompt comes from someone you don't trust.
- `check_setup.py --install` installs packages from PyPI into `~/.paper-explainer` and, on Linux,
  system libraries through `apt` only when that needs no password.
- No API keys are needed. Voice models download from Hugging Face on first use.
