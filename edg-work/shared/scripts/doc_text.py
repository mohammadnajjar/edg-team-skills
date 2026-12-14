"""Print a document as plain text in reading order, for review: .docx (headings, paragraphs and tables in order,
existing Word comments), .pdf (page by page), .xlsx (each sheet as rows).

Usage: python doc_text.py <file> [--max-chars 400000]
"""
import argparse
import re
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8")


def docx_text(path):
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    d = Document(path)
    out = []
    for el in d.element.body.iterchildren():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "p":
            p = Paragraph(el, d)
            t = p.text.strip()
            if not t:
                continue
            s = p.style.name if p.style is not None else ""
            m = re.match(r"Heading (\d)", s)
            out.append(("#" * int(m.group(1)) + " " + t) if m else ("# " + t if s == "Title" else t))
        elif tag == "tbl":
            tb = Table(el, d)
            out.append("")
            for i, row in enumerate(tb.rows):
                cells, prev = [], None
                for c in row.cells:
                    if c._tc is prev:
                        continue
                    prev = c._tc
                    cells.append(re.sub(r"\s+", " ", c.text).strip())
                out.append("| " + " | ".join(cells) + " |")
                if i == 0:
                    out.append("|" + "---|" * len(cells))
            out.append("")
    with zipfile.ZipFile(path) as z:
        if "word/comments.xml" in z.namelist():
            x = z.read("word/comments.xml").decode("utf-8")
            cs = re.findall(r"<w:comment [^>]*>(.*?)</w:comment>", x, re.S)
            if cs:
                out.append("\n## Existing Word comments")
                out += ["- " + " ".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", c)) for c in cs]
    return "\n".join(out)


def pdf_text(path):
    import pymupdf
    return "\n".join(f"\n--- page {i} ---\n{p.get_text()}" for i, p in enumerate(pymupdf.open(path), start=1))


def xlsx_text(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    out = []
    for ws in wb.worksheets:
        out.append(f"\n## sheet {ws.title}")
        for r in ws.iter_rows(values_only=True):
            if any(v is not None for v in r):
                out.append(" | ".join("" if v is None else str(v) for v in r))
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--max-chars", type=int, default=400000)
    a = ap.parse_args()
    f = a.file.lower()
    text = docx_text(a.file) if f.endswith(".docx") else pdf_text(a.file) if f.endswith(".pdf") else xlsx_text(a.file) if f.endswith(".xlsx") else open(a.file, encoding="utf-8", errors="replace").read()
    print(text[: a.max_chars])
