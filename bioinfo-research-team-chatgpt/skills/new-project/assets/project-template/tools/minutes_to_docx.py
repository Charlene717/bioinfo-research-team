#!/usr/bin/env python3
"""Turn the team minutes (Markdown) into Word files.

    python tools/minutes_to_docx.py                      # every notebook/MEETING-MINUTES*.md
    python tools/minutes_to_docx.py notebook/X.md -o out.docx

Handles the subset of Markdown the minutes use: # headings, paragraphs, "- " bullets,
pipe tables, horizontal rules, **bold**, `code` and [text](link) (the link text is kept).
Needs python-docx (pip install python-docx). The Markdown file stays the source; the Word
file is regenerated from it, never edited by hand.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

try:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
except ImportError:  # pragma: no cover
    sys.exit("python-docx is not installed: pip install python-docx")

LATIN, CJK = "Arial", "Microsoft JhengHei"
INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))")


def set_font(run, size=None, bold=None, mono=False):
    run.font.name = "Consolas" if mono else LATIN
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    fonts.set(qn("w:eastAsia"), CJK)
    run.font.color.rgb = RGBColor(0, 0, 0)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold


def add_inline(par, text, size=10.5, bold=False):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            set_font(par.add_run(part[2:-2]), size, True)
        elif part.startswith("`") and part.endswith("`"):
            set_font(par.add_run(part[1:-1]), size - 0.5, bold, mono=True)
        elif part.startswith("["):
            set_font(par.add_run(re.match(r"\[([^\]]+)\]", part).group(1)), size, bold)
        else:
            set_font(par.add_run(part), size, bold)


def shade(cell, fill="E7E6E6"):
    tcpr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def split_row(line):
    cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    return [c.strip().replace("\\|", "|") for c in cells]


def add_table(doc, rows, width_cm):
    header, body = rows[0], rows[2:] if len(rows) > 1 and set(rows[1][0]) <= set("-: ") else rows[1:]
    ncol = len(header)
    table = doc.add_table(rows=1, cols=ncol)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    def vis(t):  # East Asian characters are about twice as wide
        return sum(2 if ord(ch) > 0x2E7F else 1 for ch in t)
    lengths = [max(vis(r[i]) if i < len(r) else 0 for r in [header] + body) + 2 for i in range(ncol)]
    total = sum(min(x, 60) for x in lengths) or 1
    raw = [max(1.4, width_cm * min(x, 60) / total) for x in lengths]
    widths = [Cm(w * width_cm / sum(raw)) for w in raw]
    table.autofit = False
    for col, w in zip(table.columns, widths):
        col.width = w
    blank_header = not any(header)
    for i, text in enumerate(header):
        cell = table.rows[0].cells[i]
        cell.width = widths[i]
        cell.paragraphs[0].text = ""
        add_inline(cell.paragraphs[0], text, 9.5, True)
        if not blank_header:
            shade(cell)
    for r in body:
        cells = table.add_row().cells
        for i in range(ncol):
            cells[i].width = widths[i]
            cells[i].paragraphs[0].text = ""
            add_inline(cells[i].paragraphs[0], r[i] if i < len(r) else "", 9.5, blank_header and i == 0)
    if blank_header:  # a key/value block: drop the empty header row
        table._tbl.remove(table.rows[0]._tr)
    doc.add_paragraph()


def convert(src: Path, dst: Path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Cm(2.0))
    width_cm = 17.0
    lines = src.read_text(encoding="utf-8").splitlines()
    i, para = 0, []

    def flush():
        if para:
            add_inline(doc.add_paragraph(), " ".join(para))
            para.clear()

    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            flush()
        elif re.match(r"^\[[^\]]+\]\([^)]+\.md\)$", line.strip()):
            pass  # language-switch link: meaningless in a Word file
        elif line.startswith("#"):
            flush()
            level = len(line) - len(line.lstrip("#"))
            p = doc.add_heading(level=min(level, 4))
            add_inline(p, line.lstrip("#").strip(), {1: 18, 2: 14, 3: 12}.get(level, 11), True)
        elif line.strip() in ("---", "***"):
            flush()
        elif line.lstrip().startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            add_table(doc, rows, width_cm)
            continue
        elif re.match(r"^\s*[-*] ", line):
            flush()
            indent = (len(line) - len(line.lstrip())) // 2
            p = doc.add_paragraph(style="List Bullet" if indent == 0 else "List Bullet 2")
            add_inline(p, re.sub(r"^\s*[-*] ", "", line))
        else:
            para.append(line.strip())
        i += 1
    flush()
    doc.core_properties.title = lines[0].lstrip("# ").strip() if lines else src.stem
    doc.core_properties.author = ""
    doc.save(dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sources", nargs="*", help="Markdown files (default: notebook/MEETING-MINUTES*.md)")
    ap.add_argument("-o", "--output", help="output .docx (only with a single source)")
    a = ap.parse_args()
    root = Path(__file__).resolve().parents[1]
    sources = [Path(s) for s in a.sources] or sorted((root / "notebook").glob("MEETING-MINUTES*.md"))
    if not sources:
        sys.exit("no notebook/MEETING-MINUTES*.md found")
    if a.output and len(sources) != 1:
        sys.exit("-o needs exactly one source file")
    for src in sources:
        dst = Path(a.output) if a.output else src.with_suffix(".docx")
        convert(src, dst)
        print(f"wrote {dst}")


if __name__ == "__main__":
    main()
