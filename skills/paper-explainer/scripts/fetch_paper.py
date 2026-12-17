#!/usr/bin/env python3
"""Fetch a research paper and lay it out for reading.

Usage:
    fetch_paper.py SOURCE [--out DIR]

SOURCE can be:
    an arXiv id            1410.3394, 2401.01234v2, math/0601001
    an arXiv URL           https://arxiv.org/abs/1410.3394 (abs, pdf or html)
    any PDF URL            https://example.org/paper.pdf
    a local file           paper.pdf, main.tex
    a local LaTeX folder   ./paper-source/

Writes into DIR (default: ./papers/<slug>/):
    meta.json      title, authors, abstract, ids, links (when known)
    paper.pdf      the PDF (when available)
    paper.txt      plain text of the PDF, for searching
    source/        the LaTeX source (arXiv or local folder only)
    paper.tex      main .tex file with \\input/\\include inlined
    outline.md     section tree with line numbers in paper.tex
    equations.md   display equations in order of appearance, with labels

LaTeX source is preferred because it gives the equations exactly.
For PDF-only papers, read the PDF pages directly for the maths.
Downloaded archives are treated as untrusted data: they are only
extracted (with path checks), never executed.
"""

import argparse
import gzip
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

UA = {"User-Agent": "paper-explainer/1.0 (research paper reader)"}
ARXIV_ID = re.compile(r"^(?:arxiv:)?(\d{4}\.\d{4,5}(?:v\d+)?|[a-z\-]+(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?)$", re.I)
ARXIV_URL = re.compile(r"arxiv\.org/(?:abs|pdf|html|e-print)/([^\s?#]+?)(?:\.pdf)?/?(?:[?#].*)?$", re.I)


def http_get(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def slugify(text: str, limit: int = 60) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return s[:limit].rstrip("-") or "paper"


# ---------------------------------------------------------------- arXiv

def arxiv_meta(aid: str) -> dict:
    xml = http_get(f"https://export.arxiv.org/api/query?id_list={aid}")
    ns = {"a": "http://www.w3.org/2005/Atom"}
    entry = ET.fromstring(xml).find("a:entry", ns)
    if entry is None or entry.find("a:title", ns) is None:
        raise SystemExit(f"arXiv has no paper with id {aid}")
    clean = lambda s: re.sub(r"\s+", " ", s or "").strip()
    return {
        "title": clean(entry.findtext("a:title", "", ns)),
        "authors": [clean(a.findtext("a:name", "", ns)) for a in entry.findall("a:author", ns)],
        "abstract": clean(entry.findtext("a:summary", "", ns)),
        "published": entry.findtext("a:published", "", ns)[:10],
        "updated": entry.findtext("a:updated", "", ns)[:10],
        "arxiv_id": aid,
        "abs_url": f"https://arxiv.org/abs/{aid}",
        "pdf_url": f"https://arxiv.org/pdf/{aid}",
    }


def safe_extract(tar: tarfile.TarFile, dest: Path) -> None:
    dest = dest.resolve()
    members = []
    for m in tar.getmembers():
        target = (dest / m.name).resolve()
        if not target.is_relative_to(dest) or m.issym() or m.islnk() or m.isdev():
            continue  # skip path traversal, links and devices
        members.append(m)
    try:
        tar.extractall(dest, members=members, filter="data")
    except TypeError:  # Python < 3.12 has no filter argument
        tar.extractall(dest, members=members)


def arxiv_source(aid: str, src_dir: Path) -> bool:
    """Download and unpack the e-print. Returns True if LaTeX was found."""
    try:
        blob = http_get(f"https://arxiv.org/e-print/{aid}", timeout=120)
    except Exception as e:  # source withheld or network issue
        print(f"  (no LaTeX source: {e})", file=sys.stderr)
        return False
    src_dir.mkdir(parents=True, exist_ok=True)
    try:
        with tarfile.open(fileobj=io.BytesIO(blob), mode="r:*") as tar:
            safe_extract(tar, src_dir)
            return any(src_dir.rglob("*.tex"))
    except tarfile.ReadError:
        pass
    data = blob
    if blob[:2] == b"\x1f\x8b":
        data = gzip.decompress(blob)
    if data[:4] == b"%PDF":
        return False  # author uploaded a PDF only
    (src_dir / "main.tex").write_bytes(data)
    return True


# ---------------------------------------------------------------- LaTeX

def find_main_tex(src_dir: Path) -> Path | None:
    cands = []
    for p in src_dir.rglob("*.tex"):
        txt = p.read_text(errors="replace")
        if "\\documentclass" in txt and "\\begin{document}" in txt:
            score = len(txt) + 10000 * (p.stem.lower() in {"main", "ms", "paper", "article"})
            cands.append((score, p))
    return max(cands)[1] if cands else None


def strip_comments(line: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", line)


def inline_inputs(path: Path, root: Path, seen: set | None = None, depth: int = 0) -> str:
    seen = seen or set()
    if depth > 10 or path in seen:
        return ""
    seen.add(path)
    out = []
    for line in path.read_text(errors="replace").splitlines():
        code = strip_comments(line)
        m = re.search(r"\\(?:input|include|subfile)\{([^}]+)\}", code)
        if m:
            name = m.group(1).strip()
            for cand in (path.parent / name, root / name):
                for c in (cand, cand.with_suffix(".tex")):
                    if c.is_file():
                        out.append(f"% ---- begin {c.relative_to(root)} ----")
                        out.append(inline_inputs(c, root, seen, depth + 1))
                        out.append(f"% ---- end {c.relative_to(root)} ----")
                        break
                else:
                    continue
                break
            else:
                out.append(line)
            continue
        out.append(line)
    return "\n".join(out)


def outline(tex: str) -> str:
    rows = ["# Outline (line numbers refer to paper.tex)", ""]
    pat = re.compile(r"\\(section|subsection|subsubsection|paragraph|appendix)\*?(?:\[[^\]]*\])?\{?([^}\n]*)")
    indent = {"section": "", "subsection": "  ", "subsubsection": "    ", "paragraph": "      ", "appendix": ""}
    for i, line in enumerate(tex.splitlines(), 1):
        code = strip_comments(line)
        for m in pat.finditer(code):
            kind, title = m.group(1), m.group(2).strip() or "(untitled)"
            if kind == "appendix":
                title = "APPENDIX"
            rows.append(f"{indent[kind]}- {title}  (line {i})")
    for kw in ("abstract", "theorem", "proposition", "lemma", "definition", "assumption", "algorithm"):
        n = len(re.findall(r"\\begin\{" + kw + r"\*?\}", tex))
        if n:
            rows.append(f"\n{kw}: {n} environment(s)")
    return "\n".join(rows) + "\n"


NUMBERED = {"equation", "align", "eqnarray", "gather", "multline", "alignat", "flalign"}


def equations(tex: str) -> str:
    body = "\n".join(strip_comments(l) for l in tex.splitlines())
    pat = re.compile(
        r"\\begin\{(equation|align|eqnarray|gather|multline|alignat|flalign|displaymath)(\*?)\}(.*?)\\end\{\1\2\}"
        r"|\\\[(.*?)\\\]|\$\$(.*?)\$\$",
        re.S,
    )
    rows = [
        "# Display equations, in order of appearance",
        "",
        "`#n` counts numbered equations (one per environment). Multi-line environments",
        "may carry several numbers, so check the printed number against the PDF.",
        "",
    ]
    n = 0
    for k, m in enumerate(pat.finditer(body), 1):
        env, star = m.group(1), m.group(2)
        content = (m.group(3) or m.group(4) or m.group(5) or "").strip()
        numbered = bool(env) and env in NUMBERED and not star
        if numbered:
            n += 1
        labels = re.findall(r"\\label\{([^}]+)\}", content)
        line_no = body.count("\n", 0, m.start()) + 1
        tag = f"#{n}" if numbered else "unnumbered"
        lab = f" labels: {', '.join(labels)}" if labels else ""
        rows.append(f"## E{k} ({tag}, {env or 'display'}{star or ''}, line {line_no}){lab}\n")
        rows.append("```latex\n" + content + "\n```\n")
    return "\n".join(rows)


# ---------------------------------------------------------------- PDF

def pdf_to_text(pdf: Path, txt: Path) -> None:
    if shutil.which("pdftotext"):
        subprocess.run(["pdftotext", "-layout", str(pdf), str(txt)], check=False)
        if txt.exists() and txt.stat().st_size > 0:
            return
    try:
        from pypdf import PdfReader
        pages = PdfReader(str(pdf)).pages
        txt.write_text("\n\f\n".join((p.extract_text() or "") for p in pages))
    except ImportError:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from skill_env import find_python
        py = find_python("pypdf")          # the environment check_setup.py --install made
        code = ("import sys, pathlib; from pypdf import PdfReader; pathlib.Path(sys.argv[2]).write_text("
                "'\\n\\f\\n'.join((p.extract_text() or '') for p in PdfReader(sys.argv[1]).pages))")
        if not py or subprocess.run([py, "-c", code, str(pdf), str(txt)]).returncode != 0:
            print("  (run check_setup.py --install to extract text from PDFs)", file=sys.stderr)


# ---------------------------------------------------------------- main

def write_tex_products(src_dir: Path, out: Path) -> bool:
    main = find_main_tex(src_dir)
    if not main:
        return False
    tex = inline_inputs(main, src_dir)
    (out / "paper.tex").write_text(tex)
    (out / "outline.md").write_text(outline(tex))
    (out / "equations.md").write_text(equations(tex))
    return True


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source")
    ap.add_argument("--out", help="output folder (default ./papers/<slug>)")
    a = ap.parse_args()
    src = a.source.strip()

    meta: dict = {"source": src}
    aid = None
    if (m := ARXIV_URL.search(src)) or (m := ARXIV_ID.match(src)):
        aid = m.group(1)

    if aid:
        print(f"arXiv {aid}: fetching metadata")
        meta.update(arxiv_meta(aid))
        out = Path(a.out or f"papers/{slugify(aid + '-' + meta['title'])}")
        out.mkdir(parents=True, exist_ok=True)
        print("  downloading PDF")
        (out / "paper.pdf").write_bytes(http_get(meta["pdf_url"], timeout=120))
        pdf_to_text(out / "paper.pdf", out / "paper.txt")
        print("  downloading LaTeX source")
        has_tex = arxiv_source(aid, out / "source") and write_tex_products(out / "source", out)
    else:
        p = Path(src).expanduser()
        stem = p.stem if p.exists() else Path(src.split("?")[0]).stem
        out = Path(a.out or f"papers/{slugify(stem)}")
        out.mkdir(parents=True, exist_ok=True)
        has_tex = False
        if p.is_dir():
            shutil.copytree(p, out / "source", dirs_exist_ok=True)
            has_tex = write_tex_products(out / "source", out)
        elif p.suffix.lower() == ".tex" and p.is_file():
            (out / "source").mkdir(exist_ok=True)
            shutil.copy(p, out / "source" / p.name)
            has_tex = write_tex_products(out / "source", out)
        elif p.suffix.lower() == ".pdf" and p.is_file():
            shutil.copy(p, out / "paper.pdf")
        elif src.startswith(("http://", "https://")):
            data = http_get(src, timeout=120)
            if data[:4] != b"%PDF":
                raise SystemExit("URL did not return a PDF. Pass an arXiv id, a PDF link or a local file.")
            (out / "paper.pdf").write_bytes(data)
            meta["pdf_url"] = src
        else:
            raise SystemExit(f"Cannot read source: {src}")
        if (out / "paper.pdf").exists():
            pdf_to_text(out / "paper.pdf", out / "paper.txt")

    meta["has_latex"] = has_tex
    (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    files = sorted(f.name for f in out.iterdir())
    n_eq = (out / "equations.md").read_text().count("\n## E") if has_tex else 0
    print(json.dumps({"folder": str(out), "title": meta.get("title"), "has_latex": has_tex,
                      "display_equations": n_eq, "files": files}, indent=2))
    if not has_tex:
        print("\nNo LaTeX source: read the equations from the PDF pages themselves, not from paper.txt.")


if __name__ == "__main__":
    main()
