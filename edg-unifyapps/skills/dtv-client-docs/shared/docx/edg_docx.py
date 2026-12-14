"""EDG Word builder: one library for every Easy Data Group .docx (reports, as-is/to-be, proposals, summaries).

Two modes, one JSON block schema:

  build     (default)  python-docx from a blank document, styled from shared/brand/brand.json.
  template  (spec has "template")  clones prototype elements out of a NEUTRAL marker template
            (paragraphs/tables whose text holds a marker such as {{H1}}), like the as-is/to-be builder.

Input: a JSON spec, or Markdown (front matter + body, see parse_markdown). CLI:

    python edg_docx.py report.json [out.docx] [--version 1.2]
    python edg_docx.py notes.md [out.docx] [--md-style standard|asis] [--dump-json spec.json]

Library:

    from edg_docx import build, build_markdown, parse_markdown
    build(spec_dict, 'out.docx', base_dir='folder for relative image paths')

The spec keys, block types and rules are documented in README.md next to this file.
"""
import copy
import datetime
import hashlib
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt, RGBColor

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent
BRAND_DIR = SHARED / 'brand'
TEMPLATE = HERE / 'templates' / 'edg_report.docx'

ARABIC = re.compile('[֐-ࣿיִ-﷿ﹰ-﻿]')
LATIN = re.compile('[A-Za-zÀ-ɏ]')
TOKEN = re.compile(r'(\*\*.+?\*\*|\[\[.+?\]\]|(?<![\w*])\*(?=[^\s*])[^*\n]+?(?<=[^\s*])\*(?![\w*]))')
FILL_IN = 'FFF2CC'
EMU_PER_DXA = 635

LABELS = {
    'en': {'figure': 'Figure', 'page': 'Page', 'of': 'of', 'version': 'Version', 'contents': 'Contents',
           'prepared_for': 'Prepared for', 'prepared_by': 'Prepared by', 'date': 'Date',
           'toc_hint': 'Right-click and choose Update Field to build the contents.'},
    'ar': {'figure': 'الشكل', 'page': 'صفحة', 'of': 'من', 'version': 'الإصدار', 'contents': 'المحتويات',
           'prepared_for': 'مقدم إلى', 'prepared_by': 'إعداد', 'date': 'التاريخ',
           'toc_hint': 'انقر بزر الفأرة الأيمن واختر تحديث الحقل لبناء المحتويات.'},
}


# ================================================================== brand
def load_brand(path=None):
    """Brand tokens from shared/brand/brand.json: colours (hex), Office fonts, logos, name."""
    p = Path(path) if path else BRAND_DIR / 'brand.json'
    b = json.loads(p.read_text(encoding='utf-8'))
    office = b['fonts']['office']
    return {
        'name': b['name'],
        'c': {k: v['hex'].upper() for k, v in b['colors'].items()},
        'font': office['latin'],
        'head_font': office.get('headings', office['latin']),
        'cs_font': office.get('complex_script', office['latin']),
        'logo': str(p.parent / b['logos']['color']),
        'logo_white': str(p.parent / b['logos']['white']),
        'mark': str(p.parent / b['logos']['mark_color']),
    }


def first_strong(text):
    """'rtl' if the first strong character is Arabic/Hebrew, 'ltr' if Latin, None if neither."""
    for ch in text or '':
        if ARABIC.match(ch):
            return 'rtl'
        if LATIN.match(ch):
            return 'ltr'
    return None


def plain(text):
    """Text without inline markup (for metadata and markers)."""
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text or '')
    text = re.sub(r'\[\[(.+?)\]\]', r'[\1]', text)
    return re.sub(r'(?<![\w*])\*(?=[^\s*])([^*\n]+?)(?<=[^\s*])\*(?![\w*])', r'\1', text)


# ================================================================== XML helpers
def _el(parent, tag, **attrs):
    """Find-or-create child `w:<tag>` and set w: attributes. Order is fixed later by normalize()."""
    e = parent.find(qn('w:' + tag))
    if e is None:
        e = OxmlElement('w:' + tag)
        parent.append(e)
    for k, v in attrs.items():
        e.set(qn('w:' + k), str(v))
    return e


def _new(tag, **attrs):
    e = OxmlElement('w:' + tag)
    for k, v in attrs.items():
        e.set(qn('w:' + k), str(v))
    return e


def _shade(pr, fill):
    _el(pr, 'shd', val='clear', color='auto', fill=fill)


def _border(pr, tag, sides, val='single', sz=4, color='auto', space=0):
    b = _el(pr, tag)
    for s in sides:
        e = b.find(qn('w:' + s))
        if e is None:
            e = OxmlElement('w:' + s)
            b.append(e)
        e.set(qn('w:val'), val)
        if val not in ('nil', 'none'):
            e.set(qn('w:sz'), str(sz))
            e.set(qn('w:space'), str(space))
            e.set(qn('w:color'), color)
    return b


def _field(run_el, instr, placeholder='1'):
    """Complete field: begin / instrText / separate / placeholder / end (renders before an update too)."""
    run_el.append(_new('fldChar', fldCharType='begin'))
    it = OxmlElement('w:instrText')
    it.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    it.text = ' %s ' % instr
    run_el.append(it)
    run_el.append(_new('fldChar', fldCharType='separate'))
    t = OxmlElement('w:t')
    t.text = placeholder
    run_el.append(t)
    run_el.append(_new('fldChar', fldCharType='end'))


# OOXML requires child elements in schema order; we append freely and sort once before saving.
ORDER = {
    'tblPr': ['tblStyle', 'tblpPr', 'tblOverlap', 'bidiVisual', 'tblStyleRowBandSize', 'tblStyleColBandSize', 'tblW', 'jc',
              'tblCellSpacing', 'tblInd', 'tblBorders', 'shd', 'tblLayout', 'tblCellMar', 'tblLook', 'tblCaption',
              'tblDescription', 'tblPrChange'],
    'trPr': ['cnfStyle', 'divId', 'gridBefore', 'gridAfter', 'wBefore', 'wAfter', 'cantSplit', 'trHeight', 'tblHeader',
             'tblCellSpacing', 'jc', 'hidden', 'ins', 'del', 'trPrChange'],
    'tcPr': ['cnfStyle', 'tcW', 'gridSpan', 'hMerge', 'vMerge', 'tcBorders', 'shd', 'noWrap', 'tcMar', 'textDirection',
             'tcFitText', 'vAlign', 'hideMark'],
    'pPr': ['pStyle', 'keepNext', 'keepLines', 'pageBreakBefore', 'framePr', 'widowControl', 'numPr', 'suppressLineNumbers',
            'pBdr', 'shd', 'tabs', 'suppressAutoHyphens', 'kinsoku', 'wordWrap', 'overflowPunct', 'topLinePunct',
            'autoSpaceDE', 'autoSpaceDN', 'bidi', 'adjustRightInd', 'snapToGrid', 'spacing', 'ind', 'contextualSpacing',
            'mirrorIndents', 'suppressOverlap', 'jc', 'textDirection', 'textAlignment', 'textboxTightWrap', 'outlineLvl',
            'divId', 'cnfStyle', 'rPr', 'sectPr', 'pPrChange'],
    'rPr': ['rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps', 'strike', 'dstrike', 'outline', 'shadow',
            'emboss', 'imprint', 'noProof', 'snapToGrid', 'vanish', 'webHidden', 'color', 'spacing', 'w', 'kern',
            'position', 'sz', 'szCs', 'highlight', 'u', 'effect', 'bdr', 'shd', 'fitText', 'vertAlign', 'rtl', 'cs', 'em',
            'lang', 'eastAsianLayout', 'specVanish', 'oMath'],
    'pBdr': ['top', 'left', 'bottom', 'right', 'between', 'bar'],
    'tblBorders': ['top', 'left', 'start', 'bottom', 'right', 'end', 'insideH', 'insideV'],
    'tcBorders': ['top', 'left', 'start', 'bottom', 'right', 'end', 'insideH', 'insideV', 'tl2br', 'tr2bl'],
    'tblCellMar': ['top', 'left', 'start', 'bottom', 'right', 'end'],
    'tcMar': ['top', 'left', 'start', 'bottom', 'right', 'end'],
}


def normalize(root):
    for name, order in ORDER.items():
        rank = {qn('w:' + n): i for i, n in enumerate(order)}
        for el in root.iter(qn('w:' + name)):
            el[:] = sorted(el, key=lambda c: rank.get(c.tag, len(order)))


def _clean_core(doc, title='', subject='', version=''):
    """Metadata: EDG as author, the document's own title, nothing else (no template or tool residue)."""
    cp = doc.core_properties
    cp.title = plain(title)[:250]
    cp.subject = plain(subject)[:250]
    cp.author = 'Easy Data Group'
    cp.last_modified_by = 'Easy Data Group'
    cp.keywords = ''
    cp.comments = ''
    cp.category = ''
    cp.content_status = ''
    cp.identifier = ''
    cp.language = ''
    cp.version = str(version or '')
    cp.revision = 1
    now = datetime.datetime.now().replace(microsecond=0)
    cp.created = now
    cp.modified = now


def _fix_app_xml(path):
    """python-docx's default app.xml names a Mac Word build and Normal.dotm; write a neutral one."""
    app = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
           'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
           '<Template></Template><Application>Microsoft Office Word</Application><DocSecurity>0</DocSecurity>'
           '<Company>Easy Data Group</Company><AppVersion>16.0000</AppVersion></Properties>')
    tmp = path + '.tmp'
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            data = zin.read(it.filename)
            if it.filename == 'docProps/app.xml':
                data = app.encode('utf-8')
            zout.writestr(it, data)
    os.replace(tmp, path)


def _jpeg_if_large(path):
    """Large PNG screenshots go in as JPEG (keeps the docx small); written to %TEMP%, never next to the source."""
    if not path.lower().endswith('.png') or os.path.getsize(path) <= 1_200_000:
        return path
    from PIL import Image
    h = hashlib.md5((os.path.abspath(path) + str(os.path.getmtime(path))).encode()).hexdigest()[:16]
    out = Path(tempfile.gettempdir()) / 'edg_docx_img' / (h + '.jpg')
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(path) as im:
            im = im.convert('RGB')
            if im.width > 2400:
                im = im.resize((2400, int(im.height * 2400 / im.width)), Image.LANCZOS)
            im.save(out, quality=86, optimize=True)
    return str(out)


# ================================================================== build mode
class Report:
    """Branded Word document built block by block. See README.md for the spec."""

    def __init__(self, spec=None, base_dir='.', brand=None):
        self.spec = spec = dict(spec or {})
        self.base = Path(base_dir)
        self.B = brand or load_brand(spec.get('brand'))
        self.C = self.B['c']
        self.font, self.cs_font = self.B['font'], spec.get('cs_font') or self.B['cs_font']
        self.version = str(spec.get('version') or '')
        self.lang = 'ar' if spec.get('lang') == 'ar' else 'en'
        self.L = LABELS[self.lang]
        self.dir = spec.get('dir') or ('rtl' if self.lang == 'ar' else 'ltr')
        self.layout = spec.get('layout') or ('page' if spec.get('toc') else 'letterhead')
        self.d = Document()
        self.fig = 0
        self._break_next = False
        self._abs_rtl = {}
        self._setup_page()
        self._setup_styles()

    # ---------------------------------------------------------- helpers
    def sub(self, s):
        s = '' if s is None else str(s)
        return (s.replace('{VERSION}', self.version).replace('{DATE}', str(self.spec.get('date', '')))
                 .replace('{TITLE}', plain(self.spec.get('title', ''))))

    def color(self, c, default='ink'):
        c = c or default
        return self.C.get(c, c).upper()

    def is_rtl(self, block_dir=None, text=''):
        d = block_dir or self.dir
        if d == 'auto':
            return first_strong(plain(text)) == 'rtl'
        return d == 'rtl'

    @property
    def text_dxa(self):
        s = self.d.sections[0]
        return int((s.page_width - s.left_margin - s.right_margin) / EMU_PER_DXA)

    def _body_add(self, el):
        self.d.element.body.find(qn('w:sectPr')).addprevious(el)
        return el

    # ---------------------------------------------------------- setup
    def _setup_page(self):
        s = self.d.sections[0]
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        m = self.spec.get('margins_cm') or ([1.5, 2, 1.4, 2] if self.layout == 'letterhead' else [2.2, 2.2, 2.0, 2.2])
        s.top_margin, s.right_margin, s.bottom_margin, s.left_margin = (Cm(x) for x in m)
        s.header_distance, s.footer_distance = Cm(1.0), Cm(0.8)

    def _fonts(self, rpr):
        rf = rpr.find(qn('w:rFonts'))
        if rf is None:
            rf = OxmlElement('w:rFonts')
            rpr.insert(0, rf)
        for a in ('ascii', 'hAnsi', 'eastAsia'):
            rf.set(qn('w:' + a), self.font)
        rf.set(qn('w:cs'), self.cs_font)
        for a in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme'):
            if rf.get(qn('w:' + a)) is not None:
                del rf.attrib[qn('w:' + a)]

    def _setup_styles(self):
        st = self.d.styles
        root = st.element
        # docDefaults and every style: brand fonts in all four slots (cs too, or Arabic falls back to Times New Roman)
        dd = root.find(qn('w:docDefaults'))
        rpr_default = dd.find(qn('w:rPrDefault')).find(qn('w:rPr'))
        self._fonts(rpr_default)
        _el(rpr_default, 'lang', val='en-US', bidi='ar-SA')
        for rpr in root.iter(qn('w:rPr')):
            if rpr.find(qn('w:rFonts')) is not None:
                self._fonts(rpr)
        for c in root.iter(qn('w:color')):
            for a in ('themeColor', 'themeShade', 'themeTint'):
                if c.get(qn('w:' + a)) is not None:
                    del c.attrib[qn('w:' + a)]
        normal = st['Normal']
        normal.font.name, normal.font.size = self.font, Pt(10.5)
        normal.font.color.rgb = RGBColor.from_string(self.color('ink'))
        self._fonts(normal.element.get_or_add_rPr())
        _el(normal.element.get_or_add_rPr(), 'szCs', val=21)
        pf = normal.paragraph_format
        pf.space_before, pf.space_after, pf.line_spacing = Pt(0), Pt(6), 1.12
        scale = ((('Heading 1', 13, 'navy', 12, 4), ('Heading 2', 11.5, 'navy', 10, 3), ('Heading 3', 11, 'mid', 8, 2))
                 if self.layout == 'letterhead' else
                 (('Heading 1', 16, 'navy', 18, 6), ('Heading 2', 13, 'navy', 12, 4), ('Heading 3', 11.5, 'mid', 10, 3)))
        for name, size, col, before, after in scale:
            h = st[name]
            h.font.name, h.font.size, h.font.bold, h.font.italic = self.B['head_font'], Pt(size), True, False
            h.font.color.rgb = RGBColor.from_string(self.color(col))
            rpr = h.element.get_or_add_rPr()
            self._fonts(rpr)
            _el(rpr, 'szCs', val=int(size * 2))
            _el(rpr, 'bCs')
            hp = h.paragraph_format
            hp.space_before, hp.space_after, hp.keep_with_next, hp.line_spacing = Pt(before), Pt(after), True, 1.0
        for name in ('List Bullet', 'List Bullet 2', 'List Bullet 3', 'List Number', 'List Number 2', 'List Number 3'):
            lp = st[name].paragraph_format
            lp.space_after, lp.line_spacing = Pt(3), 1.1
        cap = st['Caption']
        cap.font.size, cap.font.bold, cap.font.italic = Pt(9), False, True
        cap.font.color.rgb = RGBColor.from_string(self.color('mid'))
        self._fonts(cap.element.get_or_add_rPr())
        zoom = self.d.settings.element.find(qn('w:zoom'))
        if zoom is not None:
            zoom.set(qn('w:percent'), '100')

    # ---------------------------------------------------------- runs and paragraphs
    def run(self, p, text, size=None, color=None, bold=False, italic=False, rtl=False, fill=None, caps=False, spacing=None):
        r = p.add_run(text)
        rpr = r._r.get_or_add_rPr()
        self._fonts(rpr)
        if bold:
            _el(rpr, 'b')
            _el(rpr, 'bCs')
        if italic:
            _el(rpr, 'i')
            _el(rpr, 'iCs')
        if caps:
            _el(rpr, 'caps')
        if color:
            _el(rpr, 'color', val=self.color(color))
        if spacing:
            _el(rpr, 'spacing', val=int(spacing))
        if size:
            _el(rpr, 'sz', val=int(round(size * 2)))
            _el(rpr, 'szCs', val=int(round(size * 2)))
        if fill:
            _shade(rpr, fill)
        if rtl:
            _el(rpr, 'rtl')
            _el(rpr, 'lang', bidi='ar-SA')
        return r

    def text(self, p, s, size=None, color=None, bold=False, italic=False, rtl=False):
        """Inline markup: **bold**, *italic*, [[fill-in]] (printed as [fill-in] on yellow)."""
        for part in TOKEN.split(self.sub(s)):
            if not part:
                continue
            if part.startswith('**') and part.endswith('**') and len(part) > 4:
                self.text(p, part[2:-2], size, color, True, italic, rtl)
            elif part.startswith('[[') and part.endswith(']]'):
                self.run(p, '[' + part[2:-2] + ']', size, color, bold, italic, rtl, fill=FILL_IN)
            elif part.startswith('*') and part.endswith('*') and len(part) > 2 and not part.startswith('**'):
                self.text(p, part[1:-1], size, color, bold, True, rtl)
            else:
                self.run(p, part, size, color, bold, italic, rtl)

    def fmt(self, p, before=None, after=None, align=None, keep=False, rtl=False, line=None, keep_lines=False):
        pf = p.paragraph_format
        if before is not None:
            pf.space_before = Pt(before)
        if after is not None:
            pf.space_after = Pt(after)
        if line is not None:
            pf.line_spacing = Pt(line) if line > 3 else line
        if keep:
            pf.keep_with_next = True
        if keep_lines:
            pf.keep_together = True
        if rtl:
            _el(p._p.get_or_add_pPr(), 'bidi')
        if align:
            # left/right are logical in Word for bidi paragraphs (start/end), so the same value mirrors correctly
            p.alignment = {'left': WD_ALIGN_PARAGRAPH.LEFT, 'start': WD_ALIGN_PARAGRAPH.LEFT,
                           'center': WD_ALIGN_PARAGRAPH.CENTER, 'right': WD_ALIGN_PARAGRAPH.RIGHT,
                           'end': WD_ALIGN_PARAGRAPH.RIGHT, 'justify': WD_ALIGN_PARAGRAPH.JUSTIFY}[align]
        return p

    def para_el(self, style=None, **kw):
        p = self.d.add_paragraph(style=style)
        self.fmt(p, **kw)
        if self._break_next:
            self._drop_tail_spacer()
            p.paragraph_format.page_break_before = True
            self._break_next = False
        return p

    def _drop_tail_spacer(self):
        """An empty spacer right after a table, before a page break, can spill onto a blank page: drop it."""
        sect = self.d.element.body.find(qn('w:sectPr'))
        last = sect.getprevious()
        if (last is not None and last.tag == qn('w:p') and not ''.join(t.text or '' for t in last.iter(qn('w:t'))).strip()
                and not list(last.iter(qn('w:drawing'))) and last.getprevious() is not None
                and last.getprevious().tag == qn('w:tbl')):
            last.getparent().remove(last)

    def _before_table(self):
        """Tables cannot carry pageBreakBefore: a pending break becomes a tiny paragraph on the new page."""
        if self._break_next:
            p = self.para_el(after=0, line=2)
            p.paragraph_format.space_before = Pt(0)

    # ---------------------------------------------------------- blocks
    def heading(self, text, level=1, dir=None, new_page=False):
        level = max(1, min(3, int(level)))
        if new_page or (level == 1 and self.spec.get('h1_new_page')):
            self._break_next = True
        rtl = self.is_rtl(dir, text)
        p = self.para_el('Heading %d' % level, rtl=rtl)
        self.text(p, text, rtl=rtl)
        return p

    def para(self, text, dir=None, align=None, size=None, color=None, italic=False, bold=False, lead=None,
             after=6, before=None, keep=False):
        rtl = self.is_rtl(dir, (lead or '') + text)
        p = self.para_el(after=after, before=before, align=align, keep=keep, rtl=rtl)
        if lead:
            self.text(p, lead + ' ', size, color or 'navy', True, italic, rtl)
        self.text(p, text, size, color, bold, italic, rtl)
        return p

    def _list(self, items, numbered, dir=None, level=1, start=None, _ctx=None):
        base = 'List Number' if numbered else 'List Bullet'
        if _ctx is None:
            def flat(xs):
                for x in xs:
                    if isinstance(x, list):
                        yield from flat(x)
                    else:
                        yield plain(x if isinstance(x, str) else x.get('text', ''))
            _ctx = {'rtl': self.is_rtl(dir, ' '.join(flat(items))), 'nums': {}, 'start': start or 1}
        rtl = _ctx['rtl']
        for it in items:
            if isinstance(it, list):
                sub = dict(_ctx, nums={})  # a nested list restarts its own numbering
                self._list(it, numbered, dir, min(level + 1, 3), _ctx=sub)
                continue
            lvl, lead, txt = level, None, it
            if isinstance(it, dict):
                lvl, lead, txt = min(3, int(it.get('level', level))), it.get('lead'), it.get('text', '')
            style = base if lvl == 1 else '%s %d' % (base, lvl)
            for deeper in [k for k in _ctx['nums'] if k[1] > lvl]:
                del _ctx['nums'][deeper]  # a new parent item restarts the sub-list under it
            p = self.para_el(style, rtl=rtl)
            if rtl or numbered:
                key = (style, lvl)
                if key not in _ctx['nums']:
                    _ctx['nums'][key] = self._num_instance(style, rtl, restart=numbered,
                                                           start=_ctx['start'] if lvl == level else 1)
                numpr = _el(p._p.get_or_add_pPr(), 'numPr')
                _el(numpr, 'ilvl', val=0)
                _el(numpr, 'numId', val=_ctx['nums'][key])
            if lead:
                self.text(p, lead + ' ', None, 'navy', True, False, rtl)
            self.text(p, txt, rtl=rtl)

    def bullets(self, items, dir=None):
        self._list(items, False, dir)

    def numbered(self, items, dir=None, start=1):
        self._list(items, True, dir, start=start)

    def _num_instance(self, style_name, rtl, restart, start=1):
        """A new w:num for one list: restarts numbering, and for RTL points at a copy of the list definition with bidi."""
        numbering = self.d.part.numbering_part.element
        spr = self.d.styles[style_name].element.pPr
        base_num = spr.numPr.numId.val
        num = next(n for n in numbering.iterchildren(qn('w:num')) if n.get(qn('w:numId')) == str(base_num))
        abs_id = num.find(qn('w:abstractNumId')).get(qn('w:val'))
        if rtl:
            if abs_id not in self._abs_rtl:
                src = next(a for a in numbering.iterchildren(qn('w:abstractNum')) if a.get(qn('w:abstractNumId')) == abs_id)
                new = copy.deepcopy(src)
                ids = [int(a.get(qn('w:abstractNumId'))) for a in numbering.iterchildren(qn('w:abstractNum'))]
                nid = str(max(ids) + 1)
                new.set(qn('w:abstractNumId'), nid)
                for tag in ('nsid', 'tmpl'):
                    e = new.find(qn('w:' + tag))
                    if e is not None:
                        new.remove(e)
                for lvl in new.iterchildren(qn('w:lvl')):
                    ppr = lvl.find(qn('w:pPr'))
                    if ppr is None:
                        ppr = OxmlElement('w:pPr')
                        lvl.append(ppr)
                    _el(ppr, 'bidi')
                first_num = numbering.find(qn('w:num'))
                (first_num.addprevious(new) if first_num is not None else numbering.append(new))
                self._abs_rtl[abs_id] = nid
            abs_id = self._abs_rtl[abs_id]
        nums = [int(n.get(qn('w:numId'))) for n in numbering.iterchildren(qn('w:num'))]
        nid = max(nums) + 1
        n = _new('num', numId=nid)
        n.append(_new('abstractNumId', val=abs_id))
        if restart:
            ov = _new('lvlOverride', ilvl=0)
            ov.append(_new('startOverride', val=start))
            n.append(ov)
        numbering.append(n)
        return nid

    def _table_frame(self, tbl, widths, rtl, ind=True, borders=True, side=90, tb=50):
        tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
        tbl.autofit = False
        pr = tbl._tbl.tblPr
        total = self.text_dxa - (side if ind else 0)
        dxa = [round(w * total / sum(widths)) for w in widths]
        dxa[-1] += total - sum(dxa)
        _el(pr, 'tblW', w=total, type='dxa')
        if ind:
            _el(pr, 'tblInd', w=side, type='dxa')  # line table text up with body text
        _el(pr, 'tblLayout', type='fixed')
        mar = _el(pr, 'tblCellMar')
        for k, v in (('top', tb), ('left', side), ('bottom', tb), ('right', side)):
            _el(mar, k, w=v, type='dxa')
        if borders:
            b = _el(pr, 'tblBorders')
            for k in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
                off = k in ('insideV', 'left', 'right')
                _el(b, k, val='nil') if off else _el(b, k, val='single', sz=4, space=0, color=self.color('line'))
        else:
            b = _el(pr, 'tblBorders')
            for k in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
                _el(b, k, val='nil')
        if rtl:
            _el(pr, 'bidiVisual')
        for col, w in zip(tbl._tbl.tblGrid.findall(qn('w:gridCol')), dxa):
            col.set(qn('w:w'), str(w))
        for row in tbl.rows:
            for cell, w in zip(row.cells, dxa):
                _el(cell._tc.get_or_add_tcPr(), 'tcW', w=w, type='dxa')
        return dxa

    def _cell_text(self, cell, text, rtl, size=10, color='ink', bold=False, align=None, keep=False):
        lines = text if isinstance(text, list) else str(text if text is not None else '').split('\n')
        for i, ln in enumerate(lines):
            p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
            self.fmt(p, before=0, after=0, line=1.05, align=align, rtl=rtl, keep=keep)
            self.text(p, ln, size, color, bold, False, rtl)

    def table(self, head, rows, widths=None, dir=None, zebra=True, align=None, size=10, first_bold=False,
              header=True, caption=None):
        ncol = len(head) if head else len(rows[0])
        widths = widths or [1] * ncol
        sample = ' '.join(plain(str(x)) for x in (head or rows[0]))
        rtl = self.is_rtl(dir, sample)
        self._before_table()
        # keep the lines just above (heading, intro) with the table
        last = self.d.element.body.find(qn('w:sectPr')).getprevious()
        if last is not None and last.tag == qn('w:p'):
            _el(last.get_or_add_pPr(), 'keepNext')
        nhead = 1 if (head and header) else 0
        tbl = self.d.add_table(rows=nhead + len(rows), cols=ncol)
        self._table_frame(tbl, widths, rtl)
        aligns = [{'l': 'left', 'c': 'center', 'r': 'right'}.get(a, a) for a in (align or [None] * ncol)]
        if nhead:
            hr = tbl.rows[0]
            _el(hr._tr.get_or_add_trPr(), 'tblHeader')
            _el(hr._tr.get_or_add_trPr(), 'cantSplit')
            for i, h in enumerate(head):
                c = hr.cells[i]
                _shade(c._tc.get_or_add_tcPr(), self.color('navy'))
                c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                self._cell_text(c, h, rtl, size, 'white', True, aligns[i], keep=True)
        keep_rows = len(rows) <= 14  # short tables stay on one page, long ones may break between rows
        for r, vals in enumerate(rows):
            tr = tbl.rows[nhead + r]
            _el(tr._tr.get_or_add_trPr(), 'cantSplit')
            for i in range(ncol):
                v = vals[i] if i < len(vals) else ''
                c = tr.cells[i]
                if zebra and r % 2 == 1:
                    _shade(c._tc.get_or_add_tcPr(), self.color('paper'))
                self._cell_text(c, v, rtl, size, 'navy' if (first_bold and i == 0) else 'ink',
                                first_bold and i == 0, aligns[i], keep=keep_rows and r < len(rows) - 1)
        if caption:
            self.caption(caption, rtl)
        else:
            self.para_el(after=0, line=6)
        return tbl

    def kv(self, pairs, dir=None, key_width=26, size=10.5):
        pairs = [tuple(p) for p in pairs]
        rtl = self.is_rtl(dir, ' '.join(plain(a) for a, _ in pairs))
        self._before_table()
        tbl = self.d.add_table(rows=len(pairs), cols=2)
        self._table_frame(tbl, [key_width, 100 - key_width], rtl, borders=False, side=110, tb=35)
        for row, (k, v) in zip(tbl.rows, pairs):
            for cell in row.cells:
                _shade(cell._tc.get_or_add_tcPr(), self.color('paper'))
            self._cell_text(row.cells[0], k, rtl, size, 'navy', True)
            self._cell_text(row.cells[1], v, rtl, size)
        self.para_el(after=0, line=6)
        return tbl

    def callout(self, title, text, dir=None, tone='navy'):
        rtl = self.is_rtl(dir, (title or '') + ' ' + text)
        self._before_table()
        tbl = self.d.add_table(rows=1, cols=1)
        self._table_frame(tbl, [1], rtl, borders=False, side=160, tb=110)
        c = tbl.rows[0].cells[0]
        tcpr = c._tc.get_or_add_tcPr()
        _shade(tcpr, self.color('paper'))
        _border(tcpr, 'tcBorders', ['left'], sz=24, color=self.color(tone))  # logical start edge, mirrors under bidiVisual
        _el(tbl.rows[0]._tr.get_or_add_trPr(), 'cantSplit')
        p = c.paragraphs[0]
        self.fmt(p, before=0, after=2 if title else 0, rtl=rtl, keep=bool(title))
        if title:
            self.text(p, title, 11, 'navy', True, False, rtl)
            p = c.add_paragraph()
            self.fmt(p, before=0, after=0, rtl=rtl)
        self.text(p, text, 10.5, 'ink', False, False, rtl)
        self.para_el(after=0, line=6)
        return tbl

    def figure(self, path, caption=None, width_cm=None, max_h_cm=17.5, numbered=True, alt=None, dir=None):
        from PIL import Image
        path = str(path if os.path.isabs(str(path)) else self.base / path)
        if not os.path.exists(path):
            raise FileNotFoundError('figure not found: ' + path)
        path = _jpeg_if_large(path)
        with Image.open(path) as im:
            ratio = im.height / im.width
        w_cm = min(width_cm or 99, self.text_dxa * EMU_PER_DXA / 360000)
        if w_cm * ratio > max_h_cm:
            w_cm = max_h_cm / ratio  # whole picture on one page
        p = self.para_el(before=6, after=3, align='center', keep=bool(caption), keep_lines=True)
        r = p.add_run()
        r.add_picture(path, width=Cm(w_cm))
        for dp in r._r.iter(qn('wp:docPr')):
            dp.set('descr', alt if alt is not None else plain(caption or ''))
        if caption:
            self.caption(caption, self.is_rtl(dir, caption), numbered)
        return p

    def caption(self, text, rtl=False, numbered=True):
        if numbered:
            self.fig += 1
            text = '%s %d. %s' % (self.L['figure'], self.fig, self.sub(text))
        p = self.para_el('Caption', after=10, align='center', rtl=rtl)
        self.text(p, text, 9, 'mid', False, True, rtl)
        return p

    def rule(self, color='red', width_cm=None, rtl=None):
        p = self.para_el(after=8, line=2, rtl=(self.dir == 'rtl') if rtl is None else rtl)
        _border(p._p.get_or_add_pPr(), 'pBdr', ['bottom'], sz=12, color=self.color(color), space=1)
        if width_cm:
            p.paragraph_format.right_indent = Emu(self.text_dxa * EMU_PER_DXA - int(width_cm * 360000))
        return p

    def toc(self, title=None, levels='1-3'):
        rtl = self.dir == 'rtl'
        p = self.para_el(after=10, rtl=rtl, keep=True)
        self.text(p, title or self.L['contents'], 16, 'navy', True, False, rtl)
        p = self.para_el(after=0, rtl=rtl)
        r = p.add_run()
        self._fonts(r._r.get_or_add_rPr())
        _field(r._r, 'TOC \\o "%s" \\h \\z \\u' % levels, self.L['toc_hint'])
        upd = self.d.settings.element.find(qn('w:updateFields'))
        if upd is None:
            self.d.settings.element.append(_new('updateFields', val='true'))
        self._break_next = True

    def spacer(self, pt=12):
        return self.para_el(after=0, line=max(2, pt))

    def pagebreak(self):
        self._break_next = True

    def sign(self, lines, dir=None):
        rtl = self.is_rtl(dir, ' '.join(lines))
        for i, line in enumerate(lines):
            p = self.para_el(before=10 if i == 0 else 0, after=0, keep=i < len(lines) - 1, rtl=rtl)
            self.text(p, line, rtl=rtl)

    # ---------------------------------------------------------- cover, header, footer
    def letterhead(self):
        """edg-* report top: logo left, document kind right, navy rule, title, subtitle, meta table. No cover page."""
        s = self.spec
        rtl = self.dir == 'rtl'
        head = self.d.add_table(rows=1, cols=2)
        self._table_frame(head, [60, 40], rtl, borders=False, side=0, tb=0, ind=False)
        left, right = head.rows[0].cells
        lp = left.paragraphs[0]
        self.fmt(lp, after=0, rtl=rtl)
        lp.add_run().add_picture(self.B['logo'], width=Cm(self.spec.get('logo_cm', 4.0)))
        right.vertical_alignment = WD_ALIGN_VERTICAL.BOTTOM
        rp = right.paragraphs[0]
        self.fmt(rp, after=0, align='right', rtl=rtl)
        self.text(rp, s.get('kind', ''), 10, 'mid', rtl=rtl)
        rule = self.para_el(after=8, line=2)
        _border(rule._p.get_or_add_pPr(), 'pBdr', ['bottom'], sz=18, color=self.color('navy'), space=6)
        title = self.para_el(after=1, keep=True, rtl=rtl)
        self.text(title, s.get('title', ''), 17, 'navy', True, False, rtl)
        if s.get('subtitle'):
            sub = self.para_el(after=8, rtl=rtl)
            self.text(sub, s['subtitle'], 11, 'mid', rtl=rtl)
        meta = [list(m) for m in s.get('meta', [])]
        if self.version and not any(plain(k).lower() in ('version', self.L['version']) for k, _ in meta):
            meta.append([self.L['version'], self.version])
        if meta:
            self.kv(meta, dir=self.dir, key_width=18)

    def cover_page(self):
        """Full cover page: logo, kind, title, subtitle, red rule, details table, classification. No spacer runs:
        the vertical position comes from one space-before value, and the body starts with pageBreakBefore."""
        s = self.spec
        rtl = self.dir == 'rtl'
        logo = self.para_el(after=0, rtl=rtl)
        logo.add_run().add_picture(self.B['logo'], width=Cm(s.get('logo_cm', 5.2)))
        if s.get('client_logo'):
            cl = str(self.base / s['client_logo'])
            p = self.para_el(before=12, after=0, rtl=rtl)
            p.add_run().add_picture(cl, height=Cm(s.get('client_logo_h_cm', 1.6)))
        top = s.get('cover_offset_pt', 150 if not s.get('client_logo') else 110)
        if s.get('kind'):
            k = self.para_el(before=top, after=6, rtl=rtl, keep=True)
            self.text(k, s['kind'], 11, 'red', True, False, rtl)
            for r in k.runs:
                _el(r._r.get_or_add_rPr(), 'caps')
            top = 0
        t = self.para_el(before=top, after=8, rtl=rtl, keep=True, line=1.0)
        self.text(t, s.get('title', ''), 28, 'navy', True, False, rtl)
        if s.get('subtitle'):
            st = self.para_el(after=10, rtl=rtl, keep=True)
            self.text(st, s['subtitle'], 14, 'mid', rtl=rtl)
        self.rule('red', width_cm=3)
        meta = [list(m) for m in s.get('meta', [])]
        if not meta:
            if s.get('client'):
                meta.append([self.L['prepared_for'], s['client']])
            meta.append([self.L['prepared_by'], self.B['name']])
            if s.get('date'):
                meta.append([self.L['date'], s['date']])
        if self.version and not any(plain(k).lower() in ('version', self.L['version']) for k, _ in meta):
            meta.append([self.L['version'], self.version])
        self.para_el(after=0, line=14)
        self.kv(meta, dir=self.dir, key_width=26)
        if s.get('classification'):
            c = self.para_el(before=36, after=0, rtl=rtl)
            self.text(c, s['classification'], 9.5, 'mid', True, False, rtl)
        self._break_next = True
        self.d.sections[0].different_first_page_header_footer = True

    def header_footer(self):
        s = self.spec
        sec = self.d.sections[0]
        rtl = self.dir == 'rtl'
        htext = s.get('header')
        if htext is None and self.layout == 'page':
            htext = plain(s.get('title', '')) + ((' | %s %s' % (self.L['version'], self.version)) if self.version else '')
        if htext:
            p = sec.header.paragraphs[0]
            self.fmt(p, after=0, align='right', rtl=rtl)
            _border(p._p.get_or_add_pPr(), 'pBdr', ['bottom'], sz=4, color=self.color('line'), space=4)
            self.text(p, htext, 8.5, 'mid', rtl=rtl)
        ftext = s.get('footer')
        if ftext is None:
            ftext = self.B['name'] + (' | ' + s['classification'] if s.get('classification') else ' | Confidential')
        p = sec.footer.paragraphs[0]
        self.fmt(p, after=0, align='center', rtl=rtl)
        if ftext:
            self.text(p, ftext + '   |   ', 8.5, 'mid', rtl=rtl)
        self.run(p, self.L['page'] + ' ', 8.5, 'mid', rtl=rtl)
        r = self.run(p, '', 8.5, 'mid', rtl=rtl)
        _field(r._r, 'PAGE', '1')
        self.run(p, ' %s ' % self.L['of'], 8.5, 'mid', rtl=rtl)
        r = self.run(p, '', 8.5, 'mid', rtl=rtl)
        _field(r._r, 'NUMPAGES', '1')

    # ---------------------------------------------------------- blocks dispatch
    def block(self, b):
        t = b.get('type')
        d = b.get('dir')
        if t in ('heading', 'h1', 'h2', 'h3'):
            lvl = int(t[1]) if t in ('h1', 'h2', 'h3') else b.get('level', 1)
            self.heading(b['text'], lvl, d, b.get('new_page', False))
        elif t in ('para', 'p'):
            self.para(b['text'], d, b.get('align'), b.get('size'), b.get('color'), b.get('italic', False),
                      b.get('bold', False), b.get('lead'))
        elif t == 'bullets':
            self.bullets(b['items'], d)
        elif t == 'numbered':
            self.numbered(b['items'], d, b.get('start', 1))
        elif t == 'table':
            self.table(b.get('head'), b['rows'], b.get('widths'), d, b.get('zebra', True), b.get('align'),
                       b.get('size', 10), b.get('first_bold', False), b.get('header', True), b.get('caption'))
        elif t in ('kv', 'meta'):
            self.kv(b['pairs'], d, b.get('key_width', 26))
        elif t == 'callout':
            self.callout(b.get('title'), b['text'], d, b.get('tone', 'navy'))
        elif t == 'figure':
            self.figure(b['path'], b.get('caption'), b.get('width_cm'), b.get('max_h_cm', 17.5), b.get('numbered', True),
                        b.get('alt'), d)
        elif t == 'toc':
            self.toc(b.get('title'), b.get('levels', '1-3'))
        elif t == 'pagebreak':
            self.pagebreak()
        elif t == 'spacer':
            self.spacer(b.get('pt', 12))
        elif t == 'rule':
            self.rule(b.get('color', 'red'), b.get('width_cm'))
        elif t == 'sign':
            self.sign(b['lines'], d)
        else:
            raise ValueError('unknown block type: %r' % t)

    def build(self, out):
        s = self.spec
        if self.layout == 'letterhead':
            self.letterhead()
        elif self.layout == 'page':
            self.cover_page()
        if s.get('toc') and not any(b.get('type') == 'toc' for b in s.get('blocks', [])):
            self.toc()
        for b in s.get('blocks', []):
            self.block(b)
        if s.get('sign'):
            self.sign(s['sign'])
        self.header_footer()
        return self.save(out)

    def save(self, out):
        s = self.spec
        title = s.get('title', '') + (': ' + s['subtitle'] if s.get('subtitle') else '')
        _clean_core(self.d, self.sub(title), self.sub(s.get('subject', s.get('kind', ''))), self.version)
        normalize(self.d.element)
        for sec in self.d.sections:
            for part in (sec.header, sec.footer, sec.first_page_header, sec.first_page_footer):
                if not part.is_linked_to_previous:
                    normalize(part._element)
        normalize(self.d.styles.element)
        normalize(self.d.part.numbering_part.element)
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        self.d.save(str(out))
        _fix_app_xml(str(out))
        return str(out)


# ================================================================== template mode (marker clone)
W_T = qn('w:t')
XS = '{http://www.w3.org/XML/1998/namespace}space'

# Markers of templates/edg_report.docx (made by templates/make_template.py).
EDG_REPORT_MARKERS = {
    'logo': '{{EDG_LOGO}}', 'kicker': '{{KICKER}}', 'title': '{{TITLE}}', 'subtitle': '{{SUBTITLE}}',
    'cover': '{{COVER_KEY}}', 'conf': '{{CLASSIFICATION}}', 'brk': '{{PAGE_BREAK}}', 'h1': '{{H1}}', 'h2': '{{H2}}',
    'h3': '{{H3}}', 'p': '{{BODY}}', 'bullet': '{{BULLET}}', 'number': '{{NUMBER}}', 'table': '{{TH}}',
    'callout': '{{CALLOUT_TITLE}}', 'figure': '{{FIGURE}}', 'caption': '{{CAPTION}}', 'spacer': '{{SPACER}}',
}


def _text_of(el):
    return ''.join(t.text or '' for t in el.iter(W_T))


def _alt_of(el):
    return ' '.join(d.get('descr', '') for d in el.iter(qn('wp:docPr')))


def set_runs(el, texts):
    """Put texts[i] into the i-th text run of el; drop extra runs; clone the last run if short."""
    texts = list(texts)
    runs = [r for r in el.iter(qn('w:r')) if r.find(W_T) is not None]
    while len(runs) < len(texts) and runs:
        nr = copy.deepcopy(runs[-1])
        runs[-1].addnext(nr)
        runs.append(nr)
    for r, t in zip(runs, texts):
        ts = r.findall(W_T)
        for x in ts[1:]:
            r.remove(x)
        for br in r.findall(qn('w:br')):
            r.remove(br)
        ts[0].text = t
        ts[0].set(XS, 'preserve')
    for r in runs[len(texts):]:
        r.getparent().remove(r)
    return el


def check_neutral(template, banned_file=None):
    """Refuse a template that is not a neutral marker template: no {{markers}}, comments, or another client's name."""
    banned_file = Path(banned_file) if banned_file else BRAND_DIR / 'banned_default.txt'
    names = []
    if banned_file.exists():
        names = [ln.strip() for ln in banned_file.read_text(encoding='utf-8').splitlines()
                 if ln.strip() and not ln.startswith('#') and ln.strip().lower() != 'microsoft']
    problems = []
    with zipfile.ZipFile(template) as z:
        parts = [n for n in z.namelist() if n.endswith('.xml') or n.endswith('.rels')]
        allxml = {n: z.read(n).decode('utf-8', 'ignore') for n in parts}
    if not any('{{' in x for n, x in allxml.items() if n.startswith('word/')):
        problems.append('no {{MARKER}} text: this is not a marker template')
    if any(n.startswith('word/comments') for n in allxml):
        problems.append('has comments')
    for n, x in allxml.items():
        if n == 'docProps/app.xml':
            continue
        text = re.sub(r'<[^>]+>', ' ', x)
        for name in names:
            if re.search(r'(?<!\w)' + re.escape(name) + r'(?!\w)', text, re.I):
                problems.append('%s mentions %r' % (n, name))
    if problems:
        raise ValueError('template %s refused: %s' % (template, '; '.join(problems)))


class MarkerDoc:
    """Clone prototypes out of a neutral marker template (port of the as-is/to-be EdgDoc)."""

    def __init__(self, template, markers, brand=None):
        check_neutral(template)
        self.B = brand or load_brand()
        self.d = Document(str(template))
        self.body = self.d.element.body
        kids = list(self.body.iterchildren())
        self.P = {}
        for key, marker in markers.items():
            hit = [el for el in kids if marker in _text_of(el) or marker in _alt_of(el)]
            if hit:
                self.P[key] = copy.deepcopy(hit[0])
        for el in kids:
            if el.tag != qn('w:sectPr'):
                self.body.remove(el)
        self.fig = 0

    def need(self, key):
        if key not in self.P:
            raise KeyError('the template has no prototype for %r' % key)
        return self.P[key]

    def add(self, el):
        self.body.find(qn('w:sectPr')).addprevious(el)
        return el

    def raw(self, key):
        return self.add(copy.deepcopy(self.need(key)))

    def para(self, key, *texts):
        return self.add(set_runs(copy.deepcopy(self.need(key)), texts))

    def multiline(self, key, lines):
        el = set_runs(copy.deepcopy(self.need(key)), lines)
        runs = [r for r in el.iter(qn('w:r')) if r.find(W_T) is not None]
        for r in runs[1:]:
            r.insert(list(r).index(r.find(W_T)), r.makeelement(qn('w:br'), {}))
        return self.add(el)

    def table(self, key, header, rows, weights=None):
        el = copy.deepcopy(self.need(key))
        trs = el.findall(qn('w:tr'))
        htr, btrs = trs[0], trs[1:] or [trs[0]]
        for tr in trs:
            el.remove(tr)
        grid = el.find(qn('w:tblGrid'))
        cols = grid.findall(qn('w:gridCol'))
        total = sum(int(c.get(qn('w:w'))) for c in cols)
        n = len(header)
        weights = weights or [1] * n
        ws = [int(total * w / sum(weights)) for w in weights]
        for c in cols:
            grid.remove(c)
        for wv in ws:
            gc = copy.deepcopy(cols[0])
            gc.set(qn('w:w'), str(wv))
            grid.append(gc)

        def mkrow(proto, vals):
            tr = copy.deepcopy(proto)
            tcs = tr.findall(qn('w:tc'))
            tcp = tcs[0]
            for tc in tcs:
                tr.remove(tc)
            for v, wv in zip(vals, ws):
                tc = copy.deepcopy(tcp)
                tcw = tc.find(qn('w:tcPr')).find(qn('w:tcW'))
                if tcw is not None:
                    tcw.set(qn('w:w'), str(wv))
                ps = tc.findall(qn('w:p'))
                for p in ps[1:]:
                    tc.remove(p)
                set_runs(ps[0], [plain(str(v))])
                tr.append(tc)
            el.append(tr)

        mkrow(htr, header)
        for i, r in enumerate(rows):
            mkrow(btrs[i % len(btrs)], r)
        return self.add(el)

    def kv_table(self, key, pairs):
        el = copy.deepcopy(self.need(key))
        trs = el.findall(qn('w:tr'))
        for tr in trs:
            el.remove(tr)
        for a, b in pairs:
            tr = copy.deepcopy(trs[0])
            tcs = tr.findall(qn('w:tc'))
            set_runs(tcs[0].find(qn('w:p')), [a])
            set_runs(tcs[-1].find(qn('w:p')), [b])
            el.append(tr)
        return self.add(el)

    def cell_callout(self, key, title, text):
        el = copy.deepcopy(self.need(key))
        tc = el.findall('.//' + qn('w:tc'))[-1]
        ps = tc.findall(qn('w:p'))
        set_runs(ps[0], [title or ''])
        if len(ps) > 1:
            set_runs(ps[1], [text])
        for p in ps[2:]:
            tc.remove(p)
        return self.add(el)

    def image(self, key, path, max_w_emu=None, max_h_emu=None):
        from PIL import Image
        el = copy.deepcopy(self.need(key))
        path = _jpeg_if_large(str(path))
        rid, _ = self.d.part.get_or_add_image(path)
        for blip in el.iter(qn('a:blip')):
            blip.set(qn('r:embed'), rid)
        ext = next(e for e in el.iter(qn('wp:extent')))
        cx0 = int(ext.get('cx'))
        w, h = Image.open(path).size
        cx = max_w_emu or cx0
        cy = int(cx * h / w)
        if max_h_emu and cy > max_h_emu:
            cy = max_h_emu
            cx = int(cy * w / h)
        for tag in ('wp:extent', 'a:ext'):
            for e in el.iter(qn(tag)):
                if e.get('cx'):
                    e.set('cx', str(cx))
                    e.set('cy', str(cy))
        for dp in el.iter(qn('wp:docPr')):
            dp.set('descr', '')
        return self.add(el)

    def replace_everywhere(self, mapping):
        """Replace marker text in headers, footers and body (e.g. {{HEADER_TEXT}})."""
        roots = [self.body]
        for sec in self.d.sections:
            for part in (sec.header, sec.footer, sec.first_page_header, sec.first_page_footer):
                if not part.is_linked_to_previous:
                    roots.append(part._element)
        for root in roots:
            for t in root.iter(W_T):
                for old, new in mapping.items():
                    if t.text and old in t.text:
                        t.text = t.text.replace(old, new)

    def rtl(self, cs_font=None):
        """Whole document right-to-left: bidi paragraphs, rtl runs with cs font, bidiVisual tables, bidi lists."""
        cs = cs_font or self.B['cs_font']

        def fix_rpr(rpr):
            rf = rpr.find(qn('w:rFonts'))
            if rf is None:
                rf = OxmlElement('w:rFonts')
                rpr.insert(0, rf)
            rf.set(qn('w:cs'), cs)
            if rf.get(qn('w:cstheme')) is not None:
                del rf.attrib[qn('w:cstheme')]
            if rpr.find(qn('w:b')) is not None:
                _el(rpr, 'bCs')
            sz = rpr.find(qn('w:sz'))
            if sz is not None:
                _el(rpr, 'szCs', val=sz.get(qn('w:val')))

        def rtl_p(p):
            ppr = p.find(qn('w:pPr'))
            if ppr is None:
                ppr = OxmlElement('w:pPr')
                p.insert(0, ppr)
            _el(ppr, 'bidi')
            for r in p.iter(qn('w:r')):
                rpr = r.find(qn('w:rPr'))
                if rpr is None:
                    rpr = OxmlElement('w:rPr')
                    r.insert(0, rpr)
                fix_rpr(rpr)
                _el(rpr, 'rtl')

        roots = [self.body]
        for sec in self.d.sections:
            for part in (sec.header, sec.footer, sec.first_page_header, sec.first_page_footer):
                if not part.is_linked_to_previous:
                    roots.append(part._element)
        for root in roots:
            for p in root.iter(qn('w:p')):
                rtl_p(p)
            for tblpr in root.iter(qn('w:tblPr')):
                _el(tblpr, 'bidiVisual')
        try:
            np_ = self.d.part.numbering_part.element
            for lvl in np_.iter(qn('w:lvl')):
                ppr = lvl.find(qn('w:pPr'))
                if ppr is None:
                    ppr = OxmlElement('w:pPr')
                    lvl.append(ppr)
                _el(ppr, 'bidi')
        except Exception:
            pass
        for rpr in self.d.styles.element.iter(qn('w:rPr')):
            fix_rpr(rpr)

    def save(self, out, core=None, version='', client_logo=None, logo_media=None):
        core = core or {}
        _clean_core(self.d, core.get('title', ''), core.get('subject', ''), version)
        normalize(self.d.element)
        for sec in self.d.sections:
            for part in (sec.header, sec.footer, sec.first_page_header, sec.first_page_footer):
                if not part.is_linked_to_previous:
                    normalize(part._element)
        normalize(self.d.styles.element)
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        tmp = str(out) + '.tmp.docx'
        self.d.save(tmp)
        with zipfile.ZipFile(tmp) as zin, zipfile.ZipFile(str(out), 'w', zipfile.ZIP_DEFLATED) as zout:
            for it in zin.infolist():
                data = zin.read(it.filename)
                if client_logo and logo_media and it.filename == logo_media:
                    data = open(client_logo, 'rb').read()
                zout.writestr(it, data)
        os.remove(tmp)
        _fix_app_xml(str(out))
        return str(out)


def build_from_template(spec, out, base_dir='.'):
    """Template mode. spec['template']: path, or 'edg_report' for templates/edg_report.docx.
    spec['markers']: {key: marker}; default EDG_REPORT_MARKERS. Blocks use the same schema as build mode, plus
    {"type": "proto", "key": k, "texts": [...]}, {"type": "raw", "key": k}, {"type": "multiline", "key": k, "lines": [...]}."""
    base = Path(base_dir)
    tpl = spec['template']
    tpl = TEMPLATE if tpl in ('edg_report', 'default') else (Path(tpl) if os.path.isabs(tpl) else base / tpl)
    markers = spec.get('markers') or EDG_REPORT_MARKERS
    doc = MarkerDoc(tpl, markers)
    version = str(spec.get('version') or '')

    def sub(s):
        return plain(str(s if s is not None else '')).replace('{VERSION}', version).replace('{DATE}', str(spec.get('date', '')))

    def cm(x):
        return int(x * 360000)

    for b in spec.get('blocks', []):
        t = b.get('type')
        if t in ('heading', 'h1', 'h2', 'h3'):
            lvl = int(t[1]) if t in ('h1', 'h2', 'h3') else int(b.get('level', 1))
            key = 'h%d' % lvl
            doc.para(key if key in doc.P else 'h2', sub(b['text']))
        elif t in ('para', 'p'):
            doc.para('p', *( [sub(b['lead']) + ' ', sub(b['text'])] if b.get('lead') else [sub(b['text'])] ))
        elif t in ('bullets', 'numbered'):
            key = 'number' if (t == 'numbered' and 'number' in doc.P) else 'bullet'
            for i, it in enumerate(x for x in b['items'] if not isinstance(x, list)):
                txt = it if isinstance(it, str) else it.get('text', '')
                if t == 'numbered' and key == 'bullet':
                    txt = '%d. %s' % (i + 1, plain(txt))
                doc.para(key, sub(txt))
        elif t == 'table':
            doc.table('table', [sub(h) for h in b['head']], [[sub(c) for c in r] for r in b['rows']], b.get('widths'))
            if 'spacer' in doc.P:
                doc.para('spacer')
        elif t in ('kv', 'meta'):
            doc.kv_table(b.get('key', 'cover'), [(sub(a), sub(v)) for a, v in b['pairs']])
        elif t == 'callout':
            if 'callout' in doc.P:
                doc.cell_callout('callout', sub(b.get('title', '')), sub(b['text']))
            else:
                doc.para('c_title', sub(b.get('title', '')))
                doc.para('c_body', sub(b['text']))
            if 'spacer' in doc.P:
                doc.para('spacer')
        elif t == 'figure':
            p = b['path'] if os.path.isabs(b['path']) else str(base / b['path'])
            doc.image(b.get('key', 'figure'), p, max_w_emu=cm(b.get('width_cm', 16.5)), max_h_emu=cm(b.get('max_h_cm', 17)))
            if b.get('caption') and 'caption' in doc.P:
                doc.fig += 1
                cap = sub(b['caption'])
                doc.para('caption', ('Figure %d. %s' % (doc.fig, cap)) if b.get('numbered', True) else cap)
        elif t == 'pagebreak':
            doc.para('brk')
        elif t == 'spacer':
            doc.para(b.get('key', 'spacer'))
        elif t == 'proto':
            doc.para(b['key'], *[sub(x) for x in b.get('texts', [])])
        elif t == 'raw':
            doc.raw(b['key'])
        elif t == 'multiline':
            doc.multiline(b['key'], [sub(x) for x in b['lines']])
        else:
            raise ValueError('unknown block type in template mode: %r' % t)
    rep = {k: sub(v) for k, v in (spec.get('replace') or {}).items()}
    rep.setdefault('{{HEADER_TEXT}}', sub(spec.get('header', spec.get('title', ''))))
    rep.setdefault('{{FOOTER_TEXT}}', sub(spec.get('footer', 'Easy Data Group | Confidential')))
    lab = LABELS['ar' if spec.get('lang') == 'ar' else 'en']
    rep.setdefault('{{PAGE_LABEL}}', lab['page'])
    rep.setdefault('{{OF_LABEL}}', lab['of'])
    doc.replace_everywhere(rep)
    if spec.get('lang') == 'ar' or spec.get('dir') == 'rtl':
        doc.rtl(spec.get('cs_font'))
    logo = spec.get('client_logo')
    title = spec.get('title', '') + (': ' + spec['subtitle'] if spec.get('subtitle') else '')
    return doc.save(out, {'title': sub(title), 'subject': sub(spec.get('subject', spec.get('kind', '')))}, version,
                    str(base / logo) if logo else None, spec.get('logo_media'))


# ================================================================== Markdown
def _md_widths(header, rows):
    n = len(header)
    lens = [max(len(header[i]), 4) for i in range(n)]
    for r in rows:
        for i in range(min(n, len(r))):
            lens[i] += len(r[i])
    tot = sum(lens)
    return [round(max(0.6, 10 * x / tot), 2) for x in lens]


def parse_markdown(md, style='standard'):
    """Markdown -> spec dict (same schema as JSON).

    Front matter (optional, first lines between '---'): key: value (title, subtitle, kind, version, lang, dir,
    layout, client, date, classification, header, footer, toc, h1_new_page).
    standard: '# ' title, '## ' heading 1, '### ' heading 2, '#### ' heading 3.
    asis    : '# ' title, '## ' subtitle, '### n. x' heading 1, '### n.n x' / '#### ' heading 2 (old md_to_blocks).
    Both: '- ' / '* ' bullets (indent 2 spaces per level), '1. ' numbered, '> ' callout ('> **Title:** text'),
    '![caption](path)' figure, pipe tables (a 2-column table before the first heading becomes the cover meta),
    '<!-- pagebreak -->' page break, '---' ignored. **bold**, *italic*, [[fill-in]] are kept as inline markup.
    """
    lines = md.replace('\r\n', '\n').split('\n')
    spec = {}
    i = 0
    if lines and lines[0].strip() == '---':
        j = 1
        while j < len(lines) and lines[j].strip() != '---':
            if ':' in lines[j]:
                k, v = lines[j].split(':', 1)
                v = v.strip().strip('"').strip("'")
                spec[k.strip()] = {'true': True, 'false': False}.get(v.lower(), v)
            j += 1
        i = j + 1
    blocks = []
    para, items, quote = [], [], []
    state = {'list': None}

    def flush():
        if para:
            blocks.append({'type': 'para', 'text': ' '.join(para)})
            para.clear()
        if items:
            blocks.append({'type': state['list'], 'items': list(items)})
            items.clear()
        if quote:
            q = ' '.join(quote)
            m = re.match(r'^\*\*(.+?):?\*\*:?\s*(.*)$', q)
            blocks.append({'type': 'callout', 'title': m.group(1), 'text': m.group(2)} if m else {'type': 'callout', 'text': q})
            quote.clear()

    def heading(level, text):
        flush()
        blocks.append({'type': 'heading', 'level': level, 'text': text})

    while i < len(lines):
        raw = lines[i].rstrip()
        s = raw.strip()
        if s.startswith('|'):
            flush()
            tbl = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                row = lines[i].strip()
                if not re.match(r'^\|[\s\-:|]+\|$', row):
                    tbl.append([c.strip() for c in row.strip('|').split('|')])
                i += 1
            if (not spec.get('meta') and not any(b['type'] == 'heading' for b in blocks) and tbl
                    and all(len(r) == 2 for r in tbl)):
                spec['meta'] = [[a, b] for a, b in tbl if a or b]
            elif tbl:
                hdr, rows = tbl[0], tbl[1:]
                blocks.append({'type': 'table', 'head': hdr, 'rows': rows, 'widths': _md_widths(hdr, rows)})
            continue
        i += 1
        if not s or s == '---':
            flush()
            continue
        if s.lower() in ('<!-- pagebreak -->', '\\pagebreak', '\\newpage'):
            flush()
            blocks.append({'type': 'pagebreak'})
            continue
        m = re.match(r'^(#{1,6})\s+(.*)$', s)
        if m:
            n, text = len(m.group(1)), m.group(2).strip()
            if n == 1 and not spec.get('title'):
                flush()
                spec['title'] = text
            elif style == 'asis':
                if n == 2 and not spec.get('subtitle'):
                    flush()
                    spec['subtitle'] = text
                elif n == 3:
                    heading(2 if re.match(r'^\d+\.\d+', plain(text)) else 1, text)
                else:
                    heading(2 if n >= 4 else 1, text)
            else:
                heading(max(1, min(3, n - 1)), text)
            continue
        m = re.match(r'^!\[(.*?)\]\((.+?)\)$', s)
        if m:
            flush()
            blocks.append({'type': 'figure', 'path': m.group(2), 'caption': m.group(1) or None})
            continue
        if s.startswith('>'):
            if para or items:
                q = list(quote)
                flush()
                quote.extend(q)
            quote.append(s.lstrip('>').strip())
            continue
        m = re.match(r'^(\s*)([-*+]|\d+[.)])\s+(.*)$', raw)
        if m:
            kind = 'numbered' if m.group(2)[0].isdigit() else 'bullets'
            if para or quote or (items and state['list'] != kind):
                flush()
            state['list'] = kind
            level = 1 + len(m.group(1).replace('\t', '  ')) // 2
            items.append({'text': m.group(3), 'level': min(level, 3)} if level > 1 else m.group(3))
            continue
        if items and raw.startswith('  '):
            last = items[-1]
            if isinstance(last, dict):
                last['text'] += ' ' + s
            else:
                items[-1] = last + ' ' + s
            continue
        if items or quote:
            flush()
        para.append(s)
    flush()
    spec['blocks'] = blocks
    return spec


# ================================================================== entry points
def build(spec, out=None, base_dir='.'):
    """Build a .docx from a spec dict; template mode when spec has 'template'. Returns the output path."""
    out = out or spec.get('out') or 'document.docx'
    out = str(out).replace('{VERSION}', str(spec.get('version', '')))
    if spec.get('template'):
        return build_from_template(spec, out, base_dir)
    return Report(spec, base_dir).build(out)


def build_markdown(md_text, out=None, base_dir='.', style='standard', **overrides):
    spec = parse_markdown(md_text, style)
    spec.update(overrides)
    return build(spec, out, base_dir)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='EDG Word builder: JSON or Markdown -> branded .docx')
    ap.add_argument('input', help='spec.json or document.md')
    ap.add_argument('out', nargs='?', help='output .docx (default: spec "out", else <input stem>.docx)')
    ap.add_argument('--version', help='overrides the spec VERSION')
    ap.add_argument('--md-style', default='standard', choices=['standard', 'asis'])
    ap.add_argument('--lang', choices=['en', 'ar'])
    ap.add_argument('--dump-json', help='write the parsed spec (useful for Markdown) and continue')
    a = ap.parse_args(argv)
    src = Path(a.input).resolve()
    text = src.read_text(encoding='utf-8-sig')
    spec = parse_markdown(text, a.md_style) if src.suffix.lower() in ('.md', '.markdown') else json.loads(text)
    if a.version:
        spec['version'] = a.version
    if a.lang:
        spec['lang'] = a.lang
    if a.dump_json:
        Path(a.dump_json).write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding='utf-8')
    out = a.out or spec.get('out') or str(src.with_suffix('.docx'))
    out = str(out).replace('{VERSION}', str(spec.get('version', '')))
    if not os.path.isabs(out) and not a.out:
        out = str(src.parent / out)
    res = build(spec, out, base_dir=str(src.parent))
    print('saved', res)
    return res


if __name__ == '__main__':
    main()
