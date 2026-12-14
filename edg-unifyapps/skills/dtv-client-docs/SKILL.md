---
name: dtv-client-docs
description: "Write DTV client documents the way EDG delivers them (for example DTV_Admin_Portal_Training_Plan_Service_Offerings_v1.1): one JSON spec per language, built into an EDG-branded Word file and PDF in English and Arabic, with a cover and details table, numbered sections, checklist, sign-off and revision history, the DTV file naming and versioning, page previews and a leak check. This skill should be used when someone needs a training plan, user guide, test report, handover note, release note or any other document for DTV, or a new version of one. Triggers include: اعمل مستند لـ DTV, بدي خطة تدريب, جهز الدليل بالعربي والانجليزي, نسخة جديدة من المستند, اعمل وورد وبي دي اف, DTV document, training plan, user guide, handover document, new version of the doc."
---

# DTV client documents (EN + AR, Word + PDF)

Every DTV deliverable is one JSON spec per language, built with the EDG Word builder in this skill (`shared/docx/edg_docx.py`, EDG brand from `shared/brand`). Same structure in both languages; the Arabic file is right-to-left.

- Fill-in template: `templates/dtv_doc_template_en.json`, `templates/dtv_doc_template_ar.json` (`[[...]]` = fill in).
- Worked example (final, sent to DTV): `examples/training_plan_v1.1_en.json`, `examples/training_plan_v1.1_ar.json`.
- Spec and block reference: `shared/docx/README.md`.
- Build: `scripts/build_dtv_doc.ps1`.

## 1. Start
1. Copy both templates to your work folder (never the client delivery folder), named after the document: `spec_<short>_en.json`, `spec_<short>_ar.json`.
2. Read the example for tone and depth. Sections are a starting point: keep Purpose first and Revision history last; rename or drop the middle ones to fit the document.
3. Write English first, then Arabic with the same sections, tables and row order.

## 2. Cover and naming
| Field | Rule |
|---|---|
| `layout` | `page` (full cover page) |
| `kind` | Document type, e.g. "Training plan" / "خطة التدريب" |
| `title` | "DTV <Product> <Document>", e.g. "DTV Admin Portal Training Plan" |
| `subtitle` | "<Phase>. <one line purpose>" |
| `client` | `Dhahran Techno Valley (DTV)` |
| `meta` | Prepared for, Prepared by (`Easy Data Group`), Reference (`DOC-xx, Jira DTVC-xx`), Date, Version (`{VERSION} (Draft/Final)`), Classification |
| `classification` | `EXTERNAL` for anything DTV receives; `INTERNAL` for EDG-only files |
| `version` | Set once; it flows into the cover, header, metadata, file name and revision history through `{VERSION}` |
| `out` | `DTV_<Product>_<Document>_<Phase>_v{VERSION}_<EXTERNAL|INTERNAL>_<EN|AR>.docx`, e.g. `DTV_Admin_Portal_Training_Plan_Service_Offerings_v{VERSION}_EXTERNAL_EN.docx` |

Dates: English `27 November 2026`; Arabic meta `27 نوفمبر 2026`.

## 3. Writing rules
- Short, plain sentences. One idea per bullet. Tables for anything with more than two attributes.
- Number headings in the text (`1. Purpose`, `1. الغرض`); the builder does not number them.
- Say only what is agreed. Unknown dates, venues or names: "To be agreed with DTV in the weekly meeting" (`يُتفق عليه مع DTV في الاجتماع الأسبوعي`), never an invented value.
- Name the Jira ticket and document reference in Purpose and on the cover.
- Environments: UAT for exercises and tests; production only as "after go-live" unless the lead says otherwise.
- No platform internals in EXTERNAL files: no block, page or automation ids, interface versions, error codes or vendor issues (`unifyapps-working-rules` rule 10).
- No other client's name, no competitor or vendor name (the leak check enforces `shared/brand/banned_default.txt`), no passwords, codes or personal emails.
- A red `callout` for safety rules (test data only, no broadcasts to real users); a `kv` block for format/details; a sign-off `kv` with empty values; a revision history table with one row per version.

## 4. Build and check
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "<this skill>\scripts\build_dtv_doc.ps1" -Specs .\spec_x_en.json,.\spec_x_ar.json -OutDir "<delivery folder>"
```
- Needs Python 3 (`pip install python-docx pillow pymupdf`) and Microsoft Word (PDF export).
- Refuses a spec that still holds `[[fill-ins]]` (`-AllowFillIns` for a draft only).
- Writes `.docx` + `.pdf` per language, page sheets in `<OutDir>\_pages`, then runs the leak check. Move `_pages` out of the delivery folder before sharing it.
- Look at every page sheet: cover, tables not cut, Arabic right-to-left, no `[fill-in]` yellow marks.

## 5. New version
1. Copy the specs, raise `version` (1.0 → 1.1), set the new date in `date` and `meta`, add a revision history row saying what changed.
2. Keep the old files; never overwrite a version that was sent.
3. Build both languages again; the file names follow the version.

## 6. Hand-off
- Send EN and AR together, PDF for reading, Word only when DTV asks to edit.
- Upload or attach as the lead decides; attach to the Jira ticket named on the cover.
