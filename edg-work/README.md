# EDG Work Skills (v1.1)

For everyone at Easy Data Group: bids, client meetings and month-end, done the same way every time. Internal to EDG.

لكل فريق Easy Data Group: الرد على المناقصات، مراجعة العروض قبل الإرسال، محاضر اجتماعات العملاء، والتايم شيت الشهري.

## What's inside / شو فيها

| Skill / agent | What it does |
|---|---|
| `rfp-to-proposal` (skill) | Reads an RFP / RFI / SOW, extracts every requirement into an Excel compliance matrix, lists clarification questions, sizes team and effort on the client's business calendar, and writes the technical proposal in the EDG brand (Word + PDF, EN / AR) from a template based on our Gulftainer and Digital Platform proposals. |
| `proposal-reviewer` (agent) | Reviews a proposal against the RFP before submission as a second reader: coverage, numbers and dates across sections and BoQ, feasibility on the KSA calendar, named people and references, risky commitments, technical truth. Returns a copy of the Word file with comments tagged [BLOCKER] [FEASIBILITY] [FIX] [TECH] [GAP] [DECISION] and a summary. Never edits the original. |
| `client-mom` (skill) | Client minutes of meeting (Word + PDF, EN or AR): pulled straight from the **Meeting Assistant** app's database (summary, topics, decisions, actions, open points), or from pasted notes / recap / transcript. Uncertain items become fill-ins, so nothing unchecked is sent. |
| `monthly-timesheet` (skill) | Monthly Zoho timesheet from evidence: Claude Code session time (only while someone was typing), calendar meetings and Zoho attendance, minute by minute, into weekly sheets ready for Zoho, with daily detail and a list of flags to confirm. |

| `project-source-of-truth` (skill) | **New.** The shared `PROJECT_CONTEXT.md` and `README.md` of a project that several people and Claude sessions work in: who is who, standing rules (who sends to the client, style, confidential sources, credentials, stable ids, working week), a dated decisions table, where the latest version of each document is. Templates included. |
| `tracker-mirror` (skill) | **New.** Jira tickets, plan tasks and meeting action items mirrored as GitHub issues (owner and state labels, acceptance checkboxes, safe to re-run, `--dry` first), a dated sync log of what moved, and closing with evidence. Script: `scripts/mirror_issues.py`. |
| `teammate-replies` (skill) | **New.** Reads what a teammate answered on Teams and on the shared GitHub repo since we last asked, matches each reply to its ask, and lists what is answered, partly answered or waiting. Reads only. |
| `deliverable-rules-reviewer` (agent) | **New.** Reviews drafts against the project's own standing rules before the lead sends them: style, confidential sources, credentials, ids, versions, decisions that made a draft stale, leftovers. Returns a findings table. Never edits. |

Shared tools (`shared/`): the EDG Word builder and brand, `build_doc.ps1` (Word + PDF + page previews + leak check), `doc_text.py` (read any docx/pdf/xlsx in order), `add_word_comments.py` (review comments into a copy), `leak_check.py`.

## Install / تركيب

Installed with the whole EDG pack: see `README.md` at the top of `EDG_Team_Skills`.

**Needs / المتطلبات:** Python 3 with `pip install python-docx pymupdf openpyxl pillow`; Microsoft Word (PDF export); for `client-mom` from recordings, the Meeting Assistant app on the same laptop.

## Example prompts / أمثلة

| عربي | English |
|---|---|
| "وصلنا RFP من العميل، جهزلي مصفوفة المتطلبات والأسئلة" + file | "Here is the RFP: build the compliance matrix and the clarification questions" |
| "اكتب العرض الفني على قالب EDG" | "Write the technical proposal in the EDG template" |
| "راجع البروبوزال قبل ما نبعته" + docx + RFP | "Review this proposal against the RFP before we submit" |
| "اكتب محضر آخر ميتنغ مع AKI" | "Write the MoM of the last AKI meeting from the recording" |
| "حوّل هالملاحظات لمحضر اجتماع بالعربي" + notes | "Turn these notes into Arabic minutes" |
| "اعمل تايم شيت هالشهر" | "Build this month's Zoho timesheet" |

## Rules / قواعد
- Client files (proposals, minutes) never carry another client's name, internal notes or `[[fill-ins]]`: the build refuses fill-ins and runs the leak check.
- Proposals: real named people, real references we may name, numbers that reconcile with the BoQ, no firm promises on outcomes the client controls.
- Minutes: only what was said and agreed; owners and dates only as said.
- Timesheet: evidence is a floor; personal and freelance work is never logged or named; Claude never types into Zoho.
- Tokens and passwords never go into chat, specs, minutes or the timesheet.
