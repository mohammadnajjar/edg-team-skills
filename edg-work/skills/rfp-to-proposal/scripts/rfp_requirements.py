"""Pull requirement sentences out of an RFP / RFI / SOW (PDF, DOCX, TXT or MD) into a compliance matrix (.xlsx).

Usage:
  python rfp_requirements.py <rfp.pdf|docx|txt|md> [more files] --out compliance_matrix.xlsx [--prefix R]

What it does:
- Reads the text (PDF with pymupdf, DOCX with python-docx including tables), tracks the current numbered section
  ("4", "4.2", "A3", "Annex A", "Section 7") and splits text into sentences.
- Keeps every sentence with requirement language (shall, must, required, should, will provide, is expected to,
  the bidder/vendor/agency/contractor ..., "provide", "submit", "include") and classifies it:
  Mandatory (shall / must / required), Desirable (should / preferred / may), Submission (submit / include in the
  proposal / response shall contain), Info (anything else kept).
- Writes one row per requirement with a stable id (R001...), the RFP section and page, the type, and empty columns
  for the proposal answer. A second sheet lists the RFP sections found.

The matrix is a starting point: read the RFP yourself, merge duplicates, split compound sentences, and add any
requirement written without the trigger words (tables, BoQ lines). Nothing is sent anywhere.
"""
import argparse
import re
import sys
from pathlib import Path

TRIGGER = re.compile(
    r"\b(shall|must|required|requires|is expected to|are expected to|should|preferred|"
    r"(the )?(bidder|vendor|agency|contractor|supplier|consultant|service provider|proposer)s?\b|"
    r"submit|include(d)? in (the|its|their) (proposal|response|offer)|provide)\b", re.I)
MANDATORY = re.compile(r"\b(shall|must|required|requires|mandatory)\b", re.I)
DESIRABLE = re.compile(r"\b(should|preferred|desirable|may|optional)\b", re.I)
SUBMISSION = re.compile(r"\b(submit|submission|include(d)? in (the|its|their) (proposal|response|offer)|"
                        r"proposal (shall|must|should) (include|contain|describe|state))\b", re.I)
SECTION = re.compile(r"^\s*((?:Annex|Appendix|Schedule|Section)\s+[A-Z0-9]+(?:\.\d+)*|[A-Z]\d+(?:\.\d+)*|\d+(?:\.\d+){0,3})"
                     r"[\s.):-]+([A-Z][^\n]{2,90})$")


def read_pdf(path):
    import pymupdf
    doc = pymupdf.open(path)
    for i, page in enumerate(doc, start=1):
        yield i, page.get_text()


def read_docx(path):
    from docx import Document
    d = Document(path)
    body = [p.text for p in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            cells = []
            for c in r.cells:
                tx = c.text.strip()
                if tx and (not cells or cells[-1] != tx):
                    cells.append(tx)
            body.append(" | ".join(cells))
    yield 1, "\n".join(body)


def read_text(path):
    yield 1, Path(path).read_text(encoding="utf-8", errors="replace")


def sentences(text):
    text = re.sub(r"-\n(?=[a-z])", "", text)          # hyphenated line breaks
    for block in re.split(r"\n\s*\n", text):
        flat = re.sub(r"\s*\n\s*", " ", block).strip()
        for s in re.split(r"(?<=[.;:!?])\s+(?=[A-Z(\"'•\-–0-9])|\s+[•▪●]\s+", flat):
            s = s.strip(" •▪●-–\t")
            if 25 <= len(s) <= 900:
                yield s


def classify(s):
    if SUBMISSION.search(s):
        return "Submission"
    if MANDATORY.search(s):
        return "Mandatory"
    if DESIRABLE.search(s):
        return "Desirable"
    return "Info"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default="compliance_matrix.xlsx")
    ap.add_argument("--prefix", default="R")
    a = ap.parse_args()

    rows, sections, seen = [], [], set()
    for f in a.files:
        ext = Path(f).suffix.lower()
        reader = read_pdf if ext == ".pdf" else read_docx if ext == ".docx" else read_text
        current = ""
        for page, text in reader(f):
            for line in text.splitlines():
                m = SECTION.match(line)
                if m and not TRIGGER.search(line):
                    current = f"{m.group(1)} {m.group(2).strip()}"
                    sections.append((Path(f).name, page, current))
            for s in sentences(text):
                # section of a sentence = last heading seen before it on this page (approximation)
                idx = text.find(s[:40])
                sec = current
                if idx >= 0:
                    before = [m for m in (SECTION.match(l) for l in text[:idx].splitlines()) if m]
                    if before:
                        sec = f"{before[-1].group(1)} {before[-1].group(2).strip()}"
                if not TRIGGER.search(s):
                    continue
                key = re.sub(r"\W+", " ", s.lower()).strip()
                if key in seen:
                    continue
                seen.add(key)
                rows.append([Path(f).name, sec, page, classify(s), s])

    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Compliance matrix"
    head = ["ID", "Source file", "RFP section", "Page", "Type", "Requirement (RFP text)", "Proposal section",
            "Response", "How EDG answers it", "Owner", "Status", "Notes / clarification question"]
    ws.append(head)
    for i, r in enumerate(rows, start=1):
        ws.append([f"{a.prefix}{i:03d}", *r, "", "", "", "", "Open", ""])
    navy = PatternFill("solid", fgColor="1F2A5C")
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = navy
        c.alignment = Alignment(wrap_text=True, vertical="center")
    widths = [7, 22, 28, 6, 12, 80, 18, 14, 50, 14, 12, 40]
    for col, w in zip("ABCDEFGHIJKL", widths):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    dv = DataValidation(type="list", formula1='"Comply,Partially comply,Not comply,Clarification needed,Not applicable"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"H2:H{max(2, len(rows) + 1)}")
    st = DataValidation(type="list", formula1='"Open,Drafted,Reviewed,Final"', allow_blank=True)
    ws.add_data_validation(st)
    st.add(f"K2:K{max(2, len(rows) + 1)}")

    ws2 = wb.create_sheet("RFP sections")
    ws2.append(["Source file", "Page", "Section"])
    for s in dict.fromkeys(sections):
        ws2.append(list(s))
    ws2.column_dimensions["A"].width = 30
    ws2.column_dimensions["C"].width = 80
    wb.save(a.out)
    counts = {t: sum(1 for r in rows if r[3] == t) for t in ("Mandatory", "Desirable", "Submission", "Info")}
    print(f"{len(rows)} requirements -> {a.out}  {counts}; {len(dict.fromkeys(sections))} sections found")


if __name__ == "__main__":
    sys.exit(main())
