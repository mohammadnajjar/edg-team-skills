# EDG brand tokens

One source of truth for Easy Data Group (EDG) colours, fonts, logo and footer. Every EDG skill reads `brand.json` instead of hard-coding values.

## Colours

| Token | Hex | Use |
|---|---|---|
| navy | `010C5A` | Primary. Titles, cover field, caption bars, table headers, ink on white |
| red | `F11744` | Accent only: dots, rules, highlights, rings, exceptions. Never body text |
| deep | `030A3F` | Darker field behind navy (film side panels) |
| ink | `1B2140` | Body text on light backgrounds |
| mid | `4A5490` | Secondary text, eyebrows, icons, captions |
| muted_on_dark | `AFB9EA` | Eyebrows and labels on navy |
| line | `D5DBF0` | Hairlines, card borders, table rules |
| tint | `E6EAF7` | Chips, icon plates, zebra rows |
| paper | `F4F6FC` | Light page/slide field, callouts |
| white | `FFFFFF` | Cards, text on navy |

Taken from the shapes of the latest client demo pack (pack 07, Water Company, Nov 2026: navy 74 uses, mid 83, line 64, paper 50, ink 46, red 27, tint 17, muted 9) and the film tokens in `film-rebrand/references/easy-data-brand.md` (deep). The pack's `theme1.xml` is the python-pptx default theme and carries no brand colours, so set colours on shapes/runs explicitly. The `2E74B5` / `1F4D78` seen in the pack summary docx are Word's default heading/hyperlink styles, not house colours.

**Retired:** `1F3864` (old edg-* report navy) and `183B56` (old PBIC proposal navy). Do not use them in new work; replace with `navy` when touching an old builder.

## Fonts

- Office (docx/pptx/xlsx): **Calibri** everywhere, including the complex-script slot (`w:cs` in Word, `a:cs` in PowerPoint), or Arabic falls back to Times New Roman.
- HTML and film: **Outfit** (variable, weights 300-600), stack `'Outfit', 'Segoe UI', Calibri, Arial, sans-serif`. The font file is `outfit-latin-wght-normal.woff2`; inline it as a data URI (`@font-face { src: url(data:font/woff2;base64,...) }`) because headless rendering will not load local files reliably.

## Footer

`CLIENT DEMO PACK | Easy Data Group` (pptx footers). The pack 07 summary docx used the variant `Easy Data Group | Client demo pack | <page>`; new docs use the token text plus a page field.

## Logos

| File | Size | Use |
|---|---|---|
| `edg_logo.png` | 1500x422 RGBA | Colour logo (navy wordmark, red/navy mark) on white/light |
| `edg_logo_white.png` | 1500x422 RGBA | Reversed (white wordmark) on navy/dark |
| `edg_mark.png` | 465x422 RGBA | Mark only, colour |
| `edg_mark_white.png` | 465x422 RGBA | Mark only, reversed |

Source: EDG's own brand folder `~/.claude/skills/film-rebrand/assets/brands/easy-data/` (`edg_color.png`, `edg_reversed.png`, `edg_mark_color.png`, `edg_mark_reversed.png`). Not taken from any client's deck. (The pack 07 pptx `image1.png` is byte-identical to `edg_reversed.png`.) The 360x72 RGB `edg-logo.png` copies in the seven `edg-*` report skills are a retired low-resolution version; switch them to `edg_logo.png`.

## banned_default.txt

Default list of other-client, competitor and vendor names for `scripts/leak_check.py`. One per line, editable. Add a new client's name here once their work is done so it can never leak into the next client's pack.
