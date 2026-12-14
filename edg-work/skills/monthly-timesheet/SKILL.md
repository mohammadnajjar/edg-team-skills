---
name: monthly-timesheet
description: "Build the monthly Zoho timesheet from evidence instead of memory: Claude Code session times per project (only time when a person was typing), calendar meetings, and optional Zoho attendance, allocated minute by minute to the Zoho rows (client, project, job), with weekly sheets ready to type into Zoho, daily detail, the evidence and a list of flags to confirm. This skill should be used at month end or week end, or when someone asks how many hours went to a project. Triggers include: اعمل التايم شيت, الساعات لهالشهر, عبي زوهو, timesheet, fill Zoho, hours per project, monthly hours."
---

# Monthly timesheet from evidence

Method and rules: `references/method.md` (read it first; it is the agreed November 2026 method). Tool: `scripts/timesheet.py`. Paths are relative to this skill.

## 1. Set up once
1. Copy `templates/timesheet_config.example.json` to your work folder as `timesheet_config.json`.
2. Set `month`, `utc_offset_hours` (4 for UAE), `week_start`, `weekend`.
3. `rows`: your Zoho rows exactly as Zoho names them (client, project, job). `into_row`: projects without a Zoho row and the row they are logged under. `fill_key`: the row that takes the rest of the attendance.
4. `folder_rules`: which Claude project folder belongs to which project (folder names are under `%USERPROFILE%\.claude\projects`). `meeting_rules`: calendar title -> project. `exclude_folders`: personal and freelance folders.
5. Run `sessions` once and read the "unmapped folders" line: map or exclude every one.

## 2. Collect the month
- **Calendar:** export the month to CSV (Outlook desktop: File > Open & Export > Import/Export > Export to a file > CSV > Calendar, pick the date range so repeating meetings are expanded). Or read the Outlook web week view in the browser (read-only) and write `meetings.csv` with columns `date,start,end,title,show_as,status,organiser`. Keep Show-as exactly (Busy / Tentative / Free).
- **Attendance (optional):** the person reads Zoho People > Attendance > Attendance summary and gives `date,first_in,last_out,total`. Claude never logs in to Zoho or types into it.

## 3. Build
```bash
python scripts/timesheet.py sessions --config timesheet_config.json --out sessions.csv          # evidence only, to check mapping
python scripts/timesheet.py build --config timesheet_config.json --meetings meetings.csv --attendance attendance.csv --out "Timesheet_Nov2026_Zoho_INTERNAL_v1.xlsx"
```
Reads about a month of transcripts in under a minute. Prints the logged total per project.

## 4. Check with the person, then hand over
1. Go through the *Assumptions & flags* sheet with the person: long days, overlapping meetings, weekends, entries without evidence. Apply the answers in the config or meetings file and rebuild as `v2`, `v3`.
2. Compare a week already in Zoho with the evidence (in November: KUDU matched to the minute, DTV evidence was about 6 h lower, as expected for a floor).
3. The person types the weekly sheets into Zoho. Keep the workbook INTERNAL: it lists folders, meetings and projects.

## Rules that matter
- Evidence is a floor. Do not invent hours to reach a target; the attendance fit fills only the agreed row.
- Personal or freelance work: excluded, never named.
- No prompt text, passwords or tokens in the workbook: summaries are written by hand.
- Time spent building the timesheet goes to the internal row.
