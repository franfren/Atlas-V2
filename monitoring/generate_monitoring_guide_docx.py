#!/usr/bin/env python3
"""
Render MONITORING_GUIDE.md into a styled .docx that matches the rest of the
project's brief styling (NAVY headings, Calibri body, Light Grid Accent 1 tables).

Self-contained markdown parser — handles the limited subset of markdown the
guide actually uses (headings, paragraphs, tables, bullets, inline bold/italic/code).
"""

import os
import re

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

MON_DIR = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(MON_DIR, "MONITORING_GUIDE.md")
OUT = os.path.join(MON_DIR, "MONITORING_GUIDE.docx")

NAVY = RGBColor(0x1f, 0x3a, 0x5f)
GRAY = RGBColor(0x66, 0x66, 0x66)
LIGHT_GRAY = RGBColor(0x99, 0x99, 0x99)


def add_styled_runs(paragraph, text):
    """Parse inline **bold**, *italic*, `code` and add as runs."""
    pattern = re.compile(r'(\*\*.+?\*\*|\*.+?\*|`[^`]+`)')
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            run = paragraph.add_run(text[pos:m.start()])
        tok = m.group(0)
        if tok.startswith("**"):
            r = paragraph.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("`"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name = "Consolas"; r.font.size = Pt(9)
        else:
            r = paragraph.add_run(tok[1:-1]); r.italic = True
        pos = m.end()
    if pos < len(text):
        paragraph.add_run(text[pos:])


def is_table_row(line):
    return line.startswith("|") and line.endswith("|")


def parse_table_block(lines, start):
    """Lines starting at index `start` form a table block. Return (rows, end_index)."""
    rows = []
    i = start
    while i < len(lines) and is_table_row(lines[i].strip()):
        cells = [c.strip() for c in lines[i].strip().split("|")[1:-1]]
        rows.append(cells)
        i += 1
    # Filter separator row (e.g., "|---|---|")
    rows = [r for r in rows if not all(re.match(r'^-+$', c) for c in r)]
    return rows, i


def add_table(doc, rows):
    if not rows: return
    n_cols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=n_cols, style="Light Grid Accent 1")
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            if ci >= n_cols: continue
            cell = table.rows[ri].cells[ci]
            cell.text = ""
            p = cell.paragraphs[0]
            add_styled_runs(p, val)
            for run in p.runs:
                run.font.size = Pt(9)
                if ri == 0:
                    run.bold = True
    doc.add_paragraph()  # spacer


def add_heading(doc, text, level):
    h = doc.add_heading("", level=level)
    run = h.add_run(text)
    run.font.color.rgb = NAVY


def build_doc():
    with open(SRC) as f:
        raw = f.read()
    lines = raw.split("\n")

    doc = Document()

    # Default body style
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10)
    normal.paragraph_format.space_after = Pt(4)

    # Title block (the first H1 in the source)
    i = 0
    while i < len(lines) and not lines[i].startswith("# "): i += 1
    title_text = lines[i][2:].strip() if i < len(lines) else "Monitoring Guide"
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title_p.add_run(title_text)
    r.bold = True; r.font.size = Pt(24); r.font.color.rgb = NAVY

    subtitle = "Strategy lifecycle: prelim → deploy → monitor → cut/keep"
    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub_p.add_run(subtitle)
    r.font.size = Pt(11); r.italic = True; r.font.color.rgb = GRAY

    doc.add_paragraph()

    i += 1
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue
        if stripped == "---":
            i += 1
            continue

        # Headings
        if stripped.startswith("### "):
            add_heading(doc, stripped[4:], 3); i += 1; continue
        if stripped.startswith("## "):
            add_heading(doc, stripped[3:], 2); i += 1; continue
        if stripped.startswith("# "):
            add_heading(doc, stripped[2:], 1); i += 1; continue

        # Tables
        if is_table_row(stripped):
            rows, i = parse_table_block(lines, i)
            add_table(doc, rows)
            continue

        # Bullet lines
        if stripped.startswith("- ") or stripped.startswith("* "):
            p = doc.add_paragraph(style="List Bullet")
            add_styled_runs(p, stripped[2:])
            i += 1
            continue

        # Numbered list (basic)
        m = re.match(r'^(\d+)\.\s+(.+)$', stripped)
        if m:
            p = doc.add_paragraph(style="List Number")
            add_styled_runs(p, m.group(2))
            i += 1
            continue

        # Blockquote
        if stripped.startswith("> "):
            p = doc.add_paragraph()
            r = p.add_run("│ ")
            r.font.color.rgb = LIGHT_GRAY; r.bold = True
            add_styled_runs(p, stripped[2:])
            for run in p.runs[1:]:
                run.font.color.rgb = GRAY; run.italic = True
            i += 1
            continue

        # Plain paragraph
        p = doc.add_paragraph()
        add_styled_runs(p, stripped)
        i += 1

    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    path = build_doc()
    print(f"Saved: {path}")
