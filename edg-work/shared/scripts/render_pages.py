"""Render PDF pages to PNG with pymupdf, optionally one contact sheet, for a visual check.

Usage:
  python render_pages.py <file.pdf> [--out DIR] [--dpi 110] [--sheet] [--cols 4] [--pages 1-3,7]

Writes <out>/<stem>_p01.png ... and, with --sheet, <out>/<stem>_sheet.png.
Default out dir: <pdf folder>/<stem>_pages
"""
import argparse
import os
import sys

try:
    import pymupdf as fitz
except ImportError:  # older pymupdf
    import fitz
from PIL import Image, ImageDraw


def parse_pages(spec, n):
    if not spec:
        return list(range(n))
    out = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a) - 1, min(int(b), n)))
        elif part:
            out.append(int(part) - 1)
    return [p for p in out if 0 <= p < n]


def make_sheet(paths, dest, cols, thumb_w=420, gap=16, label=True):
    ims = [Image.open(p).convert("RGB") for p in paths]
    thumbs = []
    for im in ims:
        s = thumb_w / im.width
        thumbs.append(im.resize((thumb_w, max(1, int(im.height * s)))))
    rows = (len(thumbs) + cols - 1) // cols
    cell_h = max(t.height for t in thumbs) + (22 if label else 0)
    W = cols * thumb_w + (cols + 1) * gap
    H = rows * cell_h + (rows + 1) * gap
    sheet = Image.new("RGB", (W, H), (230, 233, 242))
    d = ImageDraw.Draw(sheet)
    for i, t in enumerate(thumbs):
        r, c = divmod(i, cols)
        x = gap + c * (thumb_w + gap)
        y = gap + r * (cell_h + gap)
        sheet.paste(t, (x, y))
        d.rectangle([x - 1, y - 1, x + t.width, y + t.height], outline=(213, 219, 240))
        if label:
            d.text((x, y + t.height + 4), os.path.basename(paths[i]), fill=(1, 12, 90))
    sheet.save(dest)
    return dest


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf")
    ap.add_argument("--out", default=None)
    ap.add_argument("--dpi", type=int, default=110)
    ap.add_argument("--sheet", action="store_true", help="also write one contact sheet")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--pages", default=None, help="e.g. 1-3,7 (1-based)")
    a = ap.parse_args()

    pdf = os.path.abspath(a.pdf)
    stem = os.path.splitext(os.path.basename(pdf))[0]
    out = os.path.abspath(a.out or os.path.join(os.path.dirname(pdf), stem + "_pages"))
    os.makedirs(out, exist_ok=True)

    doc = fitz.open(pdf)
    zoom = a.dpi / 72.0
    written = []
    for i in parse_pages(a.pages, doc.page_count):
        pix = doc[i].get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
        p = os.path.join(out, f"{stem}_p{i + 1:02d}.png")
        pix.save(p)
        written.append(p)
    print(f"{pdf}: {doc.page_count} pages, rendered {len(written)} at {a.dpi} dpi -> {out}")
    if a.sheet and written:
        s = make_sheet(written, os.path.join(out, f"{stem}_sheet.png"), a.cols)
        print(f"sheet: {s}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
