"""Add review comments to a COPY of a Word document (the original is never changed).

Usage:
  python add_word_comments.py <proposal.docx> <comments.json> [--out <copy.docx>] [--author "EDG review"] [--initials ER]

comments.json: a list, in document order, of
  {"anchor": "exact text from the paragraph or table cell to attach to", "tag": "BLOCKER", "text": "the comment"}
The first item may use "anchor": "@start" for the review summary (attached to the first paragraph with text).
Tags: BLOCKER, FEASIBILITY, FIX, TECH, GAP, DECISION (any text works; it is written as "[TAG] ").

Matching: the anchor is looked for in body paragraphs, then in table cells (whitespace-insensitive, first match
after the previous comment's position when possible). An anchor that is not found is attached to the first
paragraph with "(anchor not found: ...)" so nothing is lost; the script reports how many matched.
Needs python-docx 1.2 or newer (Document.add_comment).
"""
import argparse
import json
import re
import sys
from pathlib import Path

from docx import Document


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip().lower()


def all_paragraphs(doc):
    out = list(doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                out.extend(cell.paragraphs)
    # keep order unique (merged cells repeat)
    seen, uniq = set(), []
    for p in out:
        if id(p._p) not in seen:
            seen.add(id(p._p))
            uniq.append(p)
    return uniq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("comments")
    ap.add_argument("--out")
    ap.add_argument("--author", default="EDG review")
    ap.add_argument("--initials", default="ER")
    a = ap.parse_args()

    src = Path(a.docx)
    out = Path(a.out) if a.out else src.with_name(src.stem + "_REVIEW.docx")
    if out.resolve() == src.resolve():
        sys.exit("Refusing to overwrite the original: give a different --out")
    items = json.loads(Path(a.comments).read_text(encoding="utf-8"))
    doc = Document(str(src))
    paras = [p for p in all_paragraphs(doc) if p.text.strip() and p.runs]
    if not paras:
        sys.exit("No text paragraphs found")
    texts = [norm(p.text) for p in paras]

    matched, last = 0, 0
    for it in items:
        tag = (it.get("tag") or "").strip().upper()
        body = (f"[{tag}] " if tag else "") + it["text"].strip()
        anchor = it.get("anchor", "@start")
        target = None
        if anchor == "@start":
            target = paras[0]
            matched += 1
        else:
            n = norm(anchor)
            order = list(range(last, len(paras))) + list(range(0, last))
            for i in order:
                if n and n in texts[i]:
                    target, last = paras[i], i
                    matched += 1
                    break
            if target is None:
                target = paras[0]
                body += f"  (anchor not found: \"{anchor[:60]}\")"
        doc.add_comment(target.runs, text=body, author=a.author, initials=a.initials)

    doc.save(str(out))
    print(f"{len(items)} comments, {matched} anchored -> {out}")


if __name__ == "__main__":
    main()
