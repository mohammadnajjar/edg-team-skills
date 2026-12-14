# Timesheet method (from the November 2026 timesheet, agreed with Mohammad)

The timesheet is built from evidence, then fitted to attendance. Evidence is a floor, not a ceiling: it misses work outside Claude and meetings (chats, Jira, building by hand, reading, calls).

## Sources
| Source | How it is read | Notes |
|---|---|---|
| Claude Code sessions | `~/.claude/projects/<folder>/*.jsonl`, timestamps only | Top-level session files; subagent transcripts are counted through the parent session. No prompt text is copied. |
| Calendar | CSV export of the month (Outlook desktop: File > Open & Export > Export to a file > CSV, Calendar, date range; or the Outlook web week view read in the browser and written to CSV) | Columns: date, start, end, title, show_as, status, organiser. |
| Attendance | Zoho People > Attendance > Attendance summary, read by the person (date, first in, last out, total) | Optional. Never typed into Zoho by Claude. |
| Claude desktop / claude.ai | No local log | Not counted. |

## Rules
1. **Literal span** (shown for evidence): per project per day, merge all session timestamps; a gap over 15 minutes ends a span; add 5 minutes per span; parallel sessions of one project count once.
2. **Attended span** (used): the same, but a timestamp counts only if a person typed a prompt in that project within the previous 30 minutes. Unattended "continue / do not stop" runs, background task notifications and context-continuation messages are not prompts.
3. **Meetings:** Busy = counted. Tentative, Free, Out of office and cancelled (Cancelled, Abgesagt) = not counted. Forwarded copies of a cancelled meeting = not counted.
4. **Each minute once:** a counted meeting minute goes to that meeting's project only; a minute with Claude work only is split equally between the projects active in it.
5. **Day** = calendar day in the person's time zone (UAE UTC+4 for EDG). Convert UTC timestamps.
6. **Attendance fit** (when attendance is given): the day's logged total = attendance total. Every row except the fill row keeps its evidence (scaled down proportionally if it exceeds attendance); the fill row (the main client, e.g. DTV) gets the rest. Nothing is added above attendance.
7. **Projects without a Zoho row** are logged inside an agreed row (in November: inside KUDU / Ai offer engine) with a cell comment naming each real project and its time.
8. **Personal and freelance work** is never logged on an EDG row and never named in a comment (exclude its folders in the config).
9. **Time spent building the timesheet** goes to the internal row, not to a client.

## Flags to resolve with the person (never guess)
- Days with evidence over 14 h (parallel or overnight work).
- Two Busy meetings of different projects at the same time: which one was attended?
- Weekend work: is the day a working day in Zoho?
- Zoho entries with no evidence (for example a cancelled meeting): keep or remove?
- Forgotten check-out (attendance 19 h+): cap at in-window evidence.
- Days with attendance but no evidence, and evidence outside every attendance window.

## Deliverable
`Timesheet_<Mon><YYYY>_Zoho_INTERNAL_v<n>.xlsx`: one sheet per week (Zoho rows x days, h:mm, totals), Daily detail, Meetings, Claude sessions, Assumptions & flags. Optional Arabic summary page for the person. INTERNAL only: it names projects, folders and meetings.
