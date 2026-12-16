# edg_docx: one Word builder for Easy Data Group

`edg_docx.py` builds every EDG `.docx` (reports, as-is/to-be, proposals, summaries, weekly/sprint/phase reports) from **JSON blocks** or **Markdown**, in the EDG brand from `../brand/brand.json`. It replaces five separate builders (see the migration table in `../../skills/edg-docs/SKILL.md`). Needs Python 3 with python-docx and Pillow.

`DOCX` below means this folder (`...\EDG_Toolkit\plugin\shared\docx`, inside the plugin `${CLAUDE_PLUGIN_ROOT}/shared/docx`).

## Usage

```
python "%DOCX%\edg_docx.py" report.json                    # output: spec "out", else report.docx next to the JSON
python "%DOCX%\edg_docx.py" report.json out\Report.docx --version 1.2
python "%DOCX%\edg_docx.py" notes.md out\Notes.docx [--md-style standard|asis] [--lang ar] [--dump-json parsed.json]
```

```python
import sys; sys.path.insert(0, r'...\plugin\shared\docx')
from edg_docx import build, build_markdown, parse_markdown, Report
build(spec_dict, 'out.docx', base_dir='folder that relative image paths start from')
```

Then: PDF with `..\scripts\office_topdf.ps1`, pages with `..\scripts\render_pages.py --sheet` (look at them), and `..\scripts\leak_check.py` on the delivery files.

## Spec (JSON)

| Key | Meaning |
|---|---|
| `version` | The one VERSION value. Printed on the cover/meta (`Version`), in the page header (cover layout), in `docProps` (`cp:version`), in `out` and any text through `{VERSION}`. `--version` overrides it |
| `layout` | `letterhead` (default: edg-* report top, logo + kind + navy rule + title + meta table, no cover page), `page` (full cover page, header from page 2; default when `toc` is true), `none` |
| `kind` | Document type: right of the logo (letterhead) or red kicker above the title (page) |
| `title`, `subtitle` | Title block; also the document title in metadata |
| `meta` | `[[label, value], ...]` details table. In `page` layout, if absent: Prepared for (`client`), Prepared by, Date (`date`), Version |
| `client`, `date`, `classification` | Cover details; `classification` (e.g. `EXTERNAL \| CONFIDENTIAL`) goes on the cover and into the footer |
| `lang` | `en` (default) or `ar` (Arabic labels; the whole document right-to-left) |
| `dir` | `ltr`, `rtl` or `auto` (each block by its first strong letter: Arabic is RTL). Default from `lang` |
| `toc` | `true` adds a contents page (TOC field, levels 1-3) after the cover |
| `h1_new_page` | `true` starts every Heading 1 on a new page (proposal style) |
| `header`, `footer` | Header text (default: title and version in `page` layout, none in letterhead); footer text before `Page X of Y` (default `Easy Data Group \| <classification or Confidential>`). `false`/`""` to drop |
| `sign` | Closing lines (kept together), e.g. `["Thank you,", "**Name**", "Easy Data Group"]` |
| `out` | Output file name; `{VERSION}` allowed |
| `subject` | Metadata subject (default: `kind`) |
| `margins_cm` | `[top, right, bottom, left]` |
| `logo_cm`, `client_logo`, `client_logo_h_cm`, `cover_offset_pt`, `cs_font` | Fine tuning (client logo only from this client's own files) |
| `template`, `markers`, `replace`, `logo_media` | Template mode, below |

Inline markup in every text: `**bold**`, `*italic*`, `[[fill-in]]` (printed `[fill-in]` on yellow), `{VERSION}`, `{DATE}`, `{TITLE}`. Cell text: `\n` for a new line.

## Blocks (`blocks: [...]`)

| `type` | Keys | Result |
|---|---|---|
| `heading` (`h1` `h2` `h3`) | `text`, `level` 1-3, `new_page` | Word Heading 1-3 styles (navy, Calibri), so the TOC finds them |
| `para` (`p`) | `text`, `lead` (bold navy lead-in), `align` left/center/right/justify, `size`, `color` (brand token or hex), `italic`, `bold` | Body paragraph |
| `bullets` | `items`: strings, `{"text", "lead", "level"}`, or a nested list for the next level | List Bullet 1-3 |
| `numbered` | same as bullets, `start` | List Number; every list restarts at 1 |
| `table` | `head`, `rows`, `widths` (relative), `align` per column (`l` `c` `r`), `zebra` (default true), `size` (10), `first_bold`, `header`, `caption` | Navy header row repeated on each page, rows never split, short tables kept on one page, width = text width |
| `kv` (`meta`) | `pairs`, `key_width` (% of width) | Two-column details table on paper fill |
| `callout` | `title`, `text`, `tone` (`navy` / `red`) | Paper box with a thick start-edge bar |
| `figure` | `path` (relative to the spec), `caption`, `width_cm`, `max_h_cm` (17.5), `numbered`, `alt` | Centered picture, never taller than a page, then `Figure n. caption`; PNG over 1.2 MB goes in as JPEG |
| `toc` | `title`, `levels` | Contents field (filled when `office_topdf.ps1` converts, or by Word on open) |
| `pagebreak` | | Next block starts a new page (pageBreakBefore, no empty page) |
| `spacer` | `pt` | Empty line of that height (no text run) |
| `rule` | `color`, `width_cm` | Horizontal rule |
| `sign` | `lines` | Closing lines kept together |
| any block | `dir` | `rtl` / `ltr` / `auto` for that block |

## Arabic and mixed documents

- `lang: "ar"` makes everything RTL with Arabic labels for figure captions, page numbers and the contents heading. For a mixed document keep `lang: "en"` and use `dir: "auto"`, or `dir: "rtl"` on single blocks.
- RTL paragraphs get `w:bidi`; their runs `w:rtl`; every run and style gets `w:rFonts w:cs="Calibri"` (no theme font, so Arabic never falls back to Times New Roman); RTL tables `w:bidiVisual`; RTL lists their own numbering with `bidi`.
- Alignment values are logical: `left` means the start edge, so it mirrors in RTL.

## Markdown

Front matter (optional) between `---` lines: `title`, `subtitle`, `kind`, `version`, `lang`, `dir`, `layout`, `client`, `date`, `classification`, `header`, `footer`, `toc`, `h1_new_page`.

| Markdown | standard | `--md-style asis` (old `md_to_blocks`) |
|---|---|---|
| `# x` | title | title |
| `## x` | heading 1 | subtitle |
| `### x` | heading 2 | heading 1 (`### 1.2 x` heading 2) |
| `#### x` | heading 3 | heading 2 |

Both: `- x` / `* x` bullets (two spaces indent per level), `1. x` numbered, `> **Title:** text` callout, `![caption](path)` figure, pipe tables (a 2-column table before the first heading becomes the cover `meta`), `<!-- pagebreak -->`. `**bold**`, `*italic*`, `[[fill-in]]` stay as markup.

## Template mode (clone a neutral marker template)

Use it when a document must keep a template's exact look (for example the as-is/to-be templates). The spec gets `"template"`: a path, or `"edg_report"` for `templates/edg_report.docx`. Prototype elements are found by marker text (or picture alt text) and cloned; everything else in the template body is dropped.

- `markers`: `{key: "{{MARKER}}"}`; default `EDG_REPORT_MARKERS` (logo, kicker, title, subtitle, cover, conf, brk, h1, h2, h3, p, bullet, number, table, callout, figure, caption, spacer).
- Blocks: the same schema (heading → `h1`..`h3`, para → `p`, bullets → `bullet`, numbered → `number`, table → `table`, kv → `cover` or `key`, callout → `callout` or `c_title`+`c_body`, figure → `figure` + `caption`, pagebreak → `brk`, spacer → `spacer`) plus `{"type": "proto", "key": k, "texts": [...]}` (fill a prototype run by run), `{"type": "raw", "key": k}` (clone as is), `{"type": "multiline", "key": k, "lines": [...]}`.
- `replace`: `{marker: text}` in headers, footers and body. `{{HEADER_TEXT}}`, `{{FOOTER_TEXT}}`, `{{PAGE_LABEL}}`, `{{OF_LABEL}}` are filled by default. `lang: "ar"` runs the RTL pass.
- `client_logo` + `logo_media` (`word/media/imageN.png`) swap a client-logo placeholder picture.
- **Guard:** a template is refused unless it contains `{{markers}}`, has no comments, and names no one from `../brand/banned_default.txt`. Never point it at another client's document.
- Markup in template mode is plain text (`**` is stripped); use `proto` with a two-run prototype for a bold lead.

`templates/edg_report.docx` is generated: `python templates\make_template.py`. Change the look in `edg_docx.Report` (or in `make_template.py`) and regenerate; never edit it by pasting from a client file. `leak_check.py` reports its `{{markers}}`: that is expected for the template, never for an output.

## Metadata

Title = title + subtitle, author and last modified by `Easy Data Group`, subject = `subject`/`kind`, version = VERSION, keywords/comments/category empty, `app.xml` neutral (company Easy Data Group, no template name). Nothing from python-docx or the template survives.

## Tests (18 Nov 2026, scratch `EDG_Toolkit\_work\docx`)

| Test | Result |
|---|---|
| (a) Same JSON through old `build_edg_doc.py` and `edg_docx.py` (weekly update, session summary, project kick-off examples): heading texts, body paragraphs, bullets, tables, rows per table, last-row text | identical (`compare.py`) |
| (b) Bilingual JSON (`dir: auto`, Arabic paragraphs, callout, bullets, numbered list, bidi table), Arabic Markdown, Arabic template mode: every Arabic paragraph `w:bidi`, every run `w:rtl` + `cs=Calibri`, Arabic tables `w:bidiVisual`, no `cstheme` in styles | 0 misses (`check_rtl.py`); PDF fonts Calibri only (no Times New Roman) |
| (c) `office_topdf.ps1` on 8 documents, `render_pages.py --sheet`, pages looked at | all converted, no Word left running |
| (d) `leak_check.py` on 9 docx + 7 pdf outputs | clean |
| Template guard: a template naming a banned client, and a document without markers | both refused |

Not covered: tracked changes and comments, footnotes, multi-column sections, landscape pages, merged table cells, images inside table cells, charts (insert them as figures), automatic heading numbers (write them in the text), TOC entries of Arabic headings in an LTR document show the number on the wrong side.
