---
name: meeting-notes-confluence
description: Use when the user pastes a meeting recap, action items, discussion points and/or a transcript (Teams, Read AI, Fathom) and wants meeting notes written as Confluence-ready markdown and uploaded as a meeting note page. Default target is the DTV Mobile Application space (DTVM) on easy-data-integration.atlassian.net. Triggers include "سجل الميتنغ", "ارفع الميتنغ على الكونفلونس", "meeting notes", "add the meeting to Confluence".
---

# Meeting Notes → Confluence

Turn what the user pastes about a meeting into a **short** Confluence meeting-note page, save it locally as markdown, and publish or update it on Confluence.

## The one rule that matters

**Only what was said in the meeting.** The user rejected a long version with extras. Never add:
- EDG internal follow-ups, risks, open questions, analysis, recommendations
- Q&A / RFP / SoW cross-references, or links to other documents
- Due dates, statuses, IDs or owners that nobody said
- Callouts correcting the auto-generated recap (just write the corrected fact)

Internal analysis, if useful, goes in a separate local file, never on the meeting page.

## Page layout

Use `template.md` in this folder. Sections, in order:

1. `# <Meeting name> — Meeting Notes` (H1 becomes the page title, not the body)
2. Small info table: Meeting (name · platform · duration), DTV attendees, EDG attendees
3. `## Summary`: the recap's one-line paragraph + its bullets
4. `## Action items`: table with `#`, `Action`, `Owner` only. Start from the recap's list; merge duplicates (e.g. two lines about the same CEC meeting become one); add an action only if it is clearly said in the transcript
5. `## Key discussion points`: one **bold topic** line followed by 2–4 plain sentences. Merge small recap topics. Target ~8 topics
6. `## Notepad: meeting transcript`: one italic line on transcription errors (speaker/word mix-ups), then the transcript as received inside a ```text block

English. Keep names exact (Fatimah Al Ashwali, Deaa Al-Khatib, Andrei Cioanca, Cristina Modreanu, Srini Vangari, Mohammad Najjar, Yamen Zarnaji, Victor Voiteanu, Abdullah Al Daej, Esam Munadher, Aljoory Al Rasheed).

**Check the recap against the transcript.** Auto recaps get facts wrong (they have called a proposal "confirmed" and garbled names/terms: "Daya" = Deaa, "Sweeney" = Srini, "Olacco CLM" = Oracle CRM, "UNS"/"DUNN" = D-U-N-S). Write the transcript's version of the fact.

## Workflow

1. **Write the md** to `<project>/what i made/Meetings/YYYY-MM-DD <Meeting name>.md`. If the date is not in the paste, ask or use the date the user gives; do not guess silently.
2. **If the file already exists**, copy it first to `Meetings/_versions/<name> (vN, <short note>).md`. Never overwrite without a copy.
3. **Credentials.** Needs your own Atlassian work email (the EDG work address, not a personal one) and an API token you create at id.atlassian.com > Security > API tokens. Best: set `CF_USER` and `CF_TOKEN` yourself in your terminal before starting Claude, so the token never enters the chat. If the token is pasted in chat, pass it only as the `CF_TOKEN` env var in the command, never write it to any file or memory, and remind the user to revoke it after publishing.
4. **Publish** with `scripts/confluence_page.py` in this skill's folder (needs `pip install markdown`):
   ```bash
   export CF_USER='<your work email>' CF_TOKEN='<token>'
   python "<this skill folder>/scripts/confluence_page.py" "<path to md>" --title "YYYY-MM-DD <Meeting name> — Meeting Notes"
   ```
   - Creates the page under the **Meeting Notes** parent if the title does not exist; otherwise updates it in place as a new version (`--message "..."`).
   - Defaults: site `https://easy-data-integration.atlassian.net/wiki`, space `DTVM`, parent `Meeting Notes` (id 554172417). Override with `--space`, `--parent-id`, `--base`.
5. **Verify**: the script re-reads the page and prints version and section checks. Report the page link, what is on it, and the revoke reminder. Reply to the user in their language (Levantine Arabic).

## Gotchas

- On this site `PUT /api/v2/pages/{id}` returns 200 but changes nothing. The script updates with v1 `PUT /rest/api/content/{id}` and re-reads to confirm.
- Markdown → storage format uses python-markdown (`tables`, `fenced_code`, `sane_lists`, xhtml). Leave a blank line before every table and list.
- `403 "caller cannot access Confluence"` means wrong email for the token, not a permission problem on the space.
