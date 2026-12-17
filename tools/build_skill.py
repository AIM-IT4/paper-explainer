#!/usr/bin/env python3
"""Rebuild paper-explainer.skill, the zip the Claude app uploads (Customize > Skills > Upload skill).

Run from anywhere:  python3 tools/build_skill.py
The archive has one top-level folder, paper-explainer/, and fixed timestamps, so the same
source always gives the same bytes.
"""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "paper-explainer"
OUT = ROOT / "paper-explainer.skill"


def main() -> None:
    files = sorted(p for p in SKILL.rglob("*")
                   if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc")
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            info = zipfile.ZipInfo(f"paper-explainer/{p.relative_to(SKILL).as_posix()}", (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if p.suffix == ".py" and p.parent.name == "scripts" else 0o644) << 16
            z.writestr(info, p.read_bytes())
    print(f"wrote {OUT.relative_to(ROOT)}: {len(files)} files, {OUT.stat().st_size / 1024:.0f} kB")


if __name__ == "__main__":
    main()
