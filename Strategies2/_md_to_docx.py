"""
Minimal markdown → docx converter for the strategy catalog files.
Supports: ATX headings, pipe tables (incl. alignment), bullet lists,
blockquotes, horizontal rules, inline **bold**, *italic*, `code`, and
plain paragraphs. Tailored to the actual content in *INDEX.md, *BRIEFS.md,
and Basis_Momentum_D1_Brief.md — not a general-purpose converter.

Usage:
    python3 _md_to_docx.py <input.md> <output.docx>
"""
import re
import sys
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


HEADING_RE   = re.compile(r"^(#{1,6})\s+(.*)$")
TABLE_SEP_RE = re.compile(r"^\s*\|?[\s:|-]+\|?\s*$")
HR_RE        = re.compile(r"^\s*([-*_])\s*\1\s*\1[-*_\s]*$")
BULLET_RE    = re.compile(r"^(\s*)([-*])\s+(.*)$")
NUMLIST_RE   = re.compile(r"^(\s*)(\d+)\.\s+(.*)$")
BLOCKQUOTE_RE = re.compile(r"^>\s?(.*)$")

# Inline formatting tokens. Order matters: code first (no inline formatting inside),
# then bold (**...**), then italic (*...*).
INLINE_RE = re.compile(
    r"(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)"
)


def _add_inline_runs(paragraph, text):
    """Split text into runs honoring **bold**, *italic*, and `code`."""
    if not text:
        paragraph.add_run("")
        return
    pieces = INLINE_RE.split(text)
    for p in pieces:
        if not p:
            continue
        if p.startswith("**") and p.endswith("**") and len(p) >= 4:
            r = paragraph.add_run(p[2:-2])
            r.bold = True
        elif p.startswith("*") and p.endswith("*") and len(p) >= 2 and not p.startswith("**"):
            r = paragraph.add_run(p[1:-1])
            r.italic = True
        elif p.startswith("`") and p.endswith("`") and len(p) >= 2:
            r = paragraph.add_run(p[1:-1])
            r.font.name = "Courier New"
        else:
            paragraph.add_run(p)


def _parse_table(lines, i):
    """Parse a pipe-table starting at lines[i]. Return (rows, alignments, next_i).
    rows[0] is header. Lines after separator are body."""
    def split_row(s):
        s = s.strip()
        if s.startswith("|"): s = s[1:]
        if s.endswith("|"): s = s[:-1]
        return [c.strip() for c in s.split("|")]

    header = split_row(lines[i])
    sep = split_row(lines[i + 1])
    aligns = []
    for c in sep:
        c = c.strip()
        if c.startswith(":") and c.endswith(":"): aligns.append("center")
        elif c.endswith(":"):                     aligns.append("right")
        else:                                     aligns.append("left")
    body = []
    j = i + 2
    while j < len(lines) and lines[j].lstrip().startswith("|"):
        body.append(split_row(lines[j]))
        j += 1
    return header, body, aligns, j


def _add_table(doc, header, body, aligns):
    rows = 1 + len(body)
    cols = len(header)
    t = doc.add_table(rows=rows, cols=cols)
    t.style = "Light Grid Accent 1"
    # Header
    for j, h in enumerate(header):
        cell = t.cell(0, j)
        cell.text = ""
        p = cell.paragraphs[0]
        _add_inline_runs(p, h)
        for run in p.runs:
            run.bold = True
            run.font.size = Pt(9)
        p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT,
                       "right": WD_ALIGN_PARAGRAPH.RIGHT,
                       "center": WD_ALIGN_PARAGRAPH.CENTER}[aligns[j]] if j < len(aligns) else WD_ALIGN_PARAGRAPH.LEFT
    # Body
    for i, row in enumerate(body, start=1):
        for j in range(cols):
            cell = t.cell(i, j)
            cell.text = ""
            p = cell.paragraphs[0]
            txt = row[j] if j < len(row) else ""
            _add_inline_runs(p, txt)
            for run in p.runs:
                run.font.size = Pt(9)
            if j < len(aligns):
                p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT,
                               "right": WD_ALIGN_PARAGRAPH.RIGHT,
                               "center": WD_ALIGN_PARAGRAPH.CENTER}[aligns[j]]


def convert(md_path, docx_path):
    with open(md_path, "r", encoding="utf-8") as f:
        text = f.read()
    lines = text.splitlines()

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10)

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]

        # Blank line → empty paragraph (skip multiple in a row)
        if not line.strip():
            i += 1
            continue

        # Horizontal rule
        if HR_RE.match(line):
            p = doc.add_paragraph()
            p.add_run("─" * 60)
            i += 1
            continue

        # Heading
        m = HEADING_RE.match(line)
        if m:
            level = len(m.group(1))
            txt = m.group(2).strip()
            h = doc.add_heading(level=min(level, 9))
            # Clear any default run and add inline-formatted content
            _add_inline_runs(h, txt)
            i += 1
            continue

        # Table (header line + separator on next line)
        if line.lstrip().startswith("|") and i + 1 < n and TABLE_SEP_RE.match(lines[i + 1]):
            header, body, aligns, j = _parse_table(lines, i)
            _add_table(doc, header, body, aligns)
            i = j
            continue

        # Blockquote (gather contiguous lines)
        if BLOCKQUOTE_RE.match(line):
            quote_lines = []
            while i < n and (BLOCKQUOTE_RE.match(lines[i]) or lines[i].strip() == ">"):
                m = BLOCKQUOTE_RE.match(lines[i])
                quote_lines.append(m.group(1) if m else "")
                i += 1
            # Render each line as its own paragraph in a quote-ish style;
            # process nested headings/tables within the quote separately.
            j2 = 0
            while j2 < len(quote_lines):
                ql = quote_lines[j2]
                # Heading inside quote
                hm = HEADING_RE.match(ql)
                if hm:
                    level = len(hm.group(1))
                    h = doc.add_heading(level=min(level, 9))
                    _add_inline_runs(h, hm.group(2).strip())
                    j2 += 1
                    continue
                # Table inside quote
                if ql.lstrip().startswith("|") and j2 + 1 < len(quote_lines) and TABLE_SEP_RE.match(quote_lines[j2 + 1]):
                    header, body, aligns, j_new = _parse_table(quote_lines, j2)
                    _add_table(doc, header, body, aligns)
                    j2 = j_new
                    continue
                if not ql.strip():
                    j2 += 1
                    continue
                p = doc.add_paragraph(style="Intense Quote")
                _add_inline_runs(p, ql)
                j2 += 1
            continue

        # Bullet list (gather contiguous bullets)
        if BULLET_RE.match(line):
            while i < n and BULLET_RE.match(lines[i]):
                m = BULLET_RE.match(lines[i])
                p = doc.add_paragraph(style="List Bullet")
                _add_inline_runs(p, m.group(3))
                i += 1
            continue

        # Numbered list
        if NUMLIST_RE.match(line):
            while i < n and NUMLIST_RE.match(lines[i]):
                m = NUMLIST_RE.match(lines[i])
                p = doc.add_paragraph(style="List Number")
                _add_inline_runs(p, m.group(3))
                i += 1
            continue

        # Plain paragraph (consume until blank line / structural line)
        para_lines = [line]
        i += 1
        while i < n:
            nxt = lines[i]
            if (not nxt.strip()
                or HEADING_RE.match(nxt)
                or HR_RE.match(nxt)
                or BULLET_RE.match(nxt)
                or NUMLIST_RE.match(nxt)
                or BLOCKQUOTE_RE.match(nxt)
                or (nxt.lstrip().startswith("|") and i + 1 < n and TABLE_SEP_RE.match(lines[i + 1]))):
                break
            para_lines.append(nxt)
            i += 1
        joined = " ".join(l.strip() for l in para_lines)
        p = doc.add_paragraph()
        _add_inline_runs(p, joined)

    doc.save(docx_path)
    return docx_path


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 _md_to_docx.py <input.md> <output.docx>")
        sys.exit(1)
    out = convert(sys.argv[1], sys.argv[2])
    print(f"Wrote: {out}")
