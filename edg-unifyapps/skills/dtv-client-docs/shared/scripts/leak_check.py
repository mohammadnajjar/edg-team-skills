"""Leak check for client deliverables. Run it on every file or folder before it leaves EDG.

Usage:
  python leak_check.py <file-or-folder> [...] [--banned names.txt] [--allow WORD ...]
                       [--media-baseline FOLDER ...] [--brand-dir DIR] [--quiet]

Scans
  .docx .pptx .xlsx (.docm .pptm .xlsm .dotx .potx): every XML/rels part, incl. docProps (core, app,
      custom), comments, notes, headers/footers, external relationship targets; plus media hashes.
  .pdf: text of every page + metadata (title, author, subject, keywords) via pymupdf; Creator/Producer
      are skipped (Office writes "Microsoft Word/PowerPoint" there by itself).
  .txt .md .html .htm .json .csv .xml .js .css .svg: as text.
Flags
  (a) banned names (default list: ../brand/banned_default.txt), whole word, case-insensitive
  (b) password-shaped strings (letters+digits+symbol token, or "password:" / "PIN:" / "pwd=" + value)
  (c) leftover template markers ({{x}}, [[x]], <<x>>, {%..%}, TODO, TBD, XXX, Lorem ipsum, PLACEHOLDER)
  (d) media whose hash also appears in another pack (--media-baseline folders); EDG's own brand images
      (brand-dir) are ignored.
Credentials files (name contains login, cred, password, passwd, secret, .env) are NEVER opened:
  reported as "credentials file, skipped".
Matched secrets are never printed: only a mask such as A*******! (len 9).
Ignored on purpose: <Application>/<AppVersion> in docProps/app.xml (Word/PowerPoint write
  "Microsoft Office ..." there by themselves), and namespace/schema URLs (schemas.microsoft.com, ...).
Exit code: 0 clean, 1 findings, 2 usage error.
"""
import argparse
import hashlib
import os
import re
import sys
import zipfile
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
BRAND_DIR = os.path.normpath(os.path.join(HERE, "..", "brand"))

OOXML = {".docx", ".docm", ".dotx", ".pptx", ".pptm", ".potx", ".xlsx", ".xlsm", ".xltx"}
TEXT = {".txt", ".md", ".html", ".htm", ".json", ".csv", ".xml", ".js", ".mjs", ".css", ".svg", ".yml", ".yaml"}
MEDIA = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".emf", ".wmf", ".svg", ".webp"}
CRED_NAME = re.compile(r"(login|logins|cred|credential|password|passwd|secret|\.env$|^\.env)", re.I)

# Strip things that legitimately carry vendor names or look random.
STRIP = [
    re.compile(r"<Application>.*?</Application>", re.S),
    re.compile(r"<AppVersion>.*?</AppVersion>", re.S),
    re.compile(r"\b(?:xmlns(?::\w+)?|Requires|Ignorable|mc:Ignorable)=\"[^\"]*\""),
    re.compile(r"https?://schemas\.[\w./-]+|https?://purl\.org[\w./-]*|https?://www\.w3\.org[\w./-]*"
               r"|https?://schemas\.openxmlformats\.org[\w./-]*|urn:schemas-microsoft-com[\w:.-]*"),
    # Spreadsheet cell/range references in charts and formulas (Sheet1!$A$2:$A$4)
    re.compile(r"<c:f>.*?</c:f>|<f>.*?</f>", re.S),
    re.compile(r"\b[\w ]{1,31}!\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?"),
    # Part names Office generates itself for embedded objects
    re.compile(r"Microsoft_(?:Excel|Word|PowerPoint|Visio)_[\w.-]+"),
]

PW_TOKEN = re.compile(r"(?<![\w@#$%^&*!?+=~-])(?=[^\s<>\"']*[A-Za-z])(?=[^\s<>\"']*\d)"
                      r"(?=[^\s<>\"']*[!@#$%^&*?+=~])[A-Za-z0-9!@#$%^&*?+=~._-]{8,40}(?![\w])")
PW_LABEL = re.compile(r"\b(password|passwd|pwd|passcode|pin|otp|secret|api[_ -]?key|token)\b\s*[:=]\s*"
                      r"(?:</?[^>]+>\s*)*([^\s<\"',;]{3,})", re.I)
MARKERS = re.compile(r"\{\{[^{}]{1,60}\}\}|\[\[[^\[\]]{1,60}\]\]|<<[A-Za-z_ ]{1,40}>>|\{%.{1,60}?%\}"
                     r"|\bTODO\b|\bTBD\b|\bXXX+\b|\bFIXME\b|\blorem ipsum\b|\bPLACEHOLDER\b|\bINSERT [A-Z ]{3,}\b")
HEXLIKE = re.compile(r"^[0-9A-Fa-f{}-]+$")


def mask(s):
    s = str(s)
    if len(s) < 8:  # short values (PINs, OTPs): reveal nothing
        return "*" * len(s) + f" (len {len(s)})"
    return f"{s[0]}{'*' * (len(s) - 2)}{s[-1]} (len {len(s)})"


def load_banned(path, allow):
    names = []
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    names.append(line)
    allow_l = {a.lower() for a in allow}
    names = [n for n in names if n.lower() not in allow_l]
    pats = [(n, re.compile(r"(?<![A-Za-z0-9])" + re.escape(n).replace(r"\ ", r"[\s_-]+") + r"(?![A-Za-z0-9])", re.I))
            for n in names]
    return pats


def file_hash(data):
    return hashlib.sha256(data).hexdigest()


def collect_baseline(folders, ignore_hashes):
    """hash -> list of 'pack-file::part' where that media appears."""
    idx = defaultdict(list)
    for folder in folders:
        for root, _, files in os.walk(folder):
            for fn in files:
                p = os.path.join(root, fn)
                ext = os.path.splitext(fn)[1].lower()
                try:
                    if ext in OOXML:
                        with zipfile.ZipFile(p) as z:
                            for n in z.namelist():
                                if "/media/" in n or n.startswith("word/media") or n.startswith("ppt/media"):
                                    h = file_hash(z.read(n))
                                    if h not in ignore_hashes:
                                        idx[h].append(f"{p}::{n}")
                    elif ext in MEDIA:
                        with open(p, "rb") as f:
                            h = file_hash(f.read())
                        if h not in ignore_hashes:
                            idx[h].append(p)
                except Exception:
                    pass
    return idx


def brand_hashes(brand_dir):
    hs = set()
    if brand_dir and os.path.isdir(brand_dir):
        for fn in os.listdir(brand_dir):
            if os.path.splitext(fn)[1].lower() in MEDIA:
                with open(os.path.join(brand_dir, fn), "rb") as f:
                    hs.add(file_hash(f.read()))
    return hs


class Report:
    def __init__(self):
        self.findings = []  # (kind, file, part, detail)
        self.skipped = []   # (file, reason)
        self.scanned = 0

    def add(self, kind, file, part, detail):
        self.findings.append((kind, file, part, detail))


def scan_text(rep, banned, file, part, text):
    for rx in STRIP:
        text = rx.sub(" ", text)
    plain = re.sub(r"<[^>]+>", " ", text) if part.endswith((".xml", ".rels", ".html", ".htm", ".svg")) else text
    for name, rx in banned:
        n = len(rx.findall(plain))
        if part.endswith(".rels"):
            n += len(rx.findall(text))  # external hyperlink targets live in attributes
        if n:
            rep.add("banned", file, part, f"'{name}' x{n}")
    seen = set()
    for m in PW_TOKEN.finditer(plain):
        tok = m.group(0).strip(".-_")
        if HEXLIKE.match(tok) or tok in seen or len(tok) < 8:
            continue
        if re.match(r"^[\w.+-]+@[\w-]+\.[\w.]+$", tok):  # e-mail address
            continue
        seen.add(tok)
        rep.add("password-shaped", file, part, mask(tok))
    for m in PW_LABEL.finditer(plain):
        val = m.group(2)
        if val in seen:
            continue
        seen.add(val)
        rep.add("credential-label", file, part, f"{m.group(1)}: {mask(val)}")
    mk = Counter(m.group(0)[:30] for m in MARKERS.finditer(plain))
    for k, n in mk.items():
        rep.add("template-marker", file, part, f"'{k}' x{n}")


def scan_ooxml(rep, banned, path, baseline, ignore_hashes):
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            low = n.lower()
            if low.endswith((".xml", ".rels", ".vml", ".txt")):
                try:
                    txt = z.read(n).decode("utf-8", "replace")
                except Exception:
                    continue
                scan_text(rep, banned, path, n, txt)
            elif "/media/" in low or "/embeddings/" in low:
                data = z.read(n)
                if "/embeddings/" in low:
                    ext = os.path.splitext(low)[1]
                    if ext in OOXML:
                        try:
                            import io
                            with zipfile.ZipFile(io.BytesIO(data)) as ez:
                                for en in ez.namelist():
                                    if en.lower().endswith((".xml", ".rels")):
                                        scan_text(rep, banned, path, f"{n}>{en}", ez.read(en).decode("utf-8", "replace"))
                        except zipfile.BadZipFile:
                            rep.add("embedded-object", path, n, f"{len(data)} bytes, unreadable (check by hand)")
                    else:
                        rep.add("embedded-object", path, n, f"{len(data)} bytes (check by hand)")
                if baseline:
                    h = file_hash(data)
                    if h in baseline and h not in ignore_hashes:
                        others = [o for o in baseline[h] if not o.startswith(path + "::")]
                        if others:
                            rep.add("media-reuse", path, n, f"same image as {len(others)} file(s) in baseline, e.g. {others[0]}")


def scan_pdf(rep, banned, path):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    doc = fitz.open(path)
    md = doc.metadata or {}
    meta = " | ".join(str(md.get(k) or "") for k in ("title", "author", "subject", "keywords"))
    if meta.strip():
        scan_text(rep, banned, path, "pdf metadata", meta)
    for i, page in enumerate(doc):
        scan_text(rep, banned, path, f"page {i + 1}", page.get_text())
    doc.close()


def scan_file(rep, banned, path, baseline, ignore_hashes):
    fn = os.path.basename(path)
    ext = os.path.splitext(fn)[1].lower()
    if fn.startswith("~$"):
        return
    if CRED_NAME.search(fn):
        rep.skipped.append((path, f"credentials file, skipped ({os.path.getsize(path)} bytes, not opened)"))
        return
    try:
        if ext in OOXML:
            scan_ooxml(rep, banned, path, baseline, ignore_hashes)
        elif ext == ".pdf":
            scan_pdf(rep, banned, path)
        elif ext in TEXT:
            with open(path, "rb") as f:
                txt = f.read().decode("utf-8", "replace")
            scan_text(rep, banned, path, fn, txt)
        else:
            return
        rep.scanned += 1
    except zipfile.BadZipFile:
        rep.add("unreadable", path, "", "not a valid Office zip")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--banned", default=os.path.join(BRAND_DIR, "banned_default.txt"),
                    help="file with one banned name per line")
    ap.add_argument("--allow", nargs="*", default=[], help="names to permit for this run")
    ap.add_argument("--media-baseline", nargs="*", default=[], help="folders of OTHER clients' packs")
    ap.add_argument("--brand-dir", default=BRAND_DIR, help="EDG brand images ignored by the media check")
    ap.add_argument("--quiet", action="store_true", help="counts only, no locations")
    a = ap.parse_args()

    banned = load_banned(a.banned, a.allow)
    ign = brand_hashes(a.brand_dir)
    baseline = collect_baseline(a.media_baseline, ign) if a.media_baseline else None

    rep = Report()
    for p in a.paths:
        if not os.path.exists(p):
            print(f"not found: {p}")
            return 2
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__", ".venv")]
                for fn in sorted(files):
                    scan_file(rep, banned, os.path.join(root, fn), baseline, ign)
        else:
            scan_file(rep, banned, p, baseline, ign)

    by_kind = Counter(k for k, *_ in rep.findings)
    print(f"leak_check: scanned {rep.scanned} file(s), {len(banned)} banned names, "
          f"{len(rep.findings)} finding(s)" + (f", {len(rep.skipped)} skipped" if rep.skipped else ""))
    for path, why in rep.skipped:
        print(f"  SKIP {path}: {why}")
    for k, n in sorted(by_kind.items()):
        print(f"  {k}: {n}")
    if not a.quiet:
        for k, f, part, d in rep.findings:
            print(f"  [{k}] {f}" + (f" :: {part}" if part else "") + f" -> {d}")
    print("RESULT: " + ("FINDINGS" if rep.findings else "CLEAN"))
    return 1 if rep.findings else 0


if __name__ == "__main__":
    sys.exit(main())
