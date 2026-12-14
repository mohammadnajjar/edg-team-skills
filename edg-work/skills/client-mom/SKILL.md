---
name: client-mom
description: "Write the minutes of a client meeting (MoM) as an EDG-branded Word + PDF in English or Arabic: meeting details, purpose, discussion items, decisions, action items with owner and ETA, open points. Source is either a meeting recorded by the Meeting Assistant app (pulled straight from its database) or a pasted recap, notes or transcript (Teams, Read AI, Fathom). This skill should be used after any client meeting, demo, workshop or steering committee when minutes are needed. Triggers include: اكتب محضر الاجتماع, اعمل MoM, محضر الميتنغ, minutes of meeting, write the MoM, meeting minutes for the client. For DTV meeting notes on Confluence use meeting-notes-confluence instead."
---

# Client minutes of meeting (MoM)

Minutes are a record the client can hold us to. They say only what was said and agreed, in short bullets, with every action owned and dated. Paths are relative to this skill; shared tools are in `../../shared`.

## 1. Get the content
**A. From the Meeting Assistant app** (meeting recorded and analysed on this laptop):
```bash
python scripts/mom_from_meeting_assistant.py --list
python scripts/mom_from_meeting_assistant.py --meeting latest --client "AKI" --type "Online (Teams), prototype review" --tz "UAE (UTC+4)" --edg "Mohammad Najjar, <colleague>" --out work/spec_mom.json
```
It reads the app's database read-only and fills: Purpose (summary), Discussion items (chapters and key points), Decisions, Action items (owner, due date or "To be agreed"), Open points (blockers and open questions). Language follows the meeting (Arabic when most of the analysis is Arabic; `--lang en|ar` to force). Anything the app marked uncertain, every missing owner and the meeting title become `[[fill-ins]]`, so the final build refuses the file until someone checks it.

**B. From pasted notes, recap or transcript:** copy `templates/mom_template_en.json` to `work/spec_mom.json` and fill it from what was pasted.

## 2. Check and write (both sources)
- **Only what was said.** No analysis, recommendations, internal follow-ups, risks or dates that nobody said. Internal thoughts go in a separate internal note, never in the MoM.
- **Check the recap against the transcript or the recording.** Auto recaps mishear names and terms and turn proposals into "agreed". Write the transcript's version; when the two disagree and you cannot tell, ask the person who was there.
- Names exactly as the people write them; client people first, then Easy Data Group.
- Actions: one owner (a name or a party), one verb, an ETA only if said, otherwise "To be agreed" (`يُتفق عليه`). Merge duplicates.
- Decisions: only what was agreed in the meeting. A proposal still under discussion goes to Open points.
- Short bullets, sub-bullets for details. 4 to 8 discussion topics for a one-hour meeting.
- Title: `<Client>: <meeting title>`; file name `<Client>_<Meeting>_MoM_<YYMMDD>_<EN|AR>.docx`.
- The closing line gives the client two business days to correct the minutes.

## 3. Build and send
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "../../shared/scripts/build_doc.ps1" -Specs "work/spec_mom.json" -OutDir "<client>/MoM"
```
- Refuses the file while any `[[fill-in]]` is left (use `-AllowFillIns` only to preview a draft).
- Look at the page sheet in `<OutDir>\_pages`, then move `_pages` out of the folder you send.
- Send the PDF within one business day of the meeting, with the Word file only if the client edits minutes. Put the action items into the team's tracker (Jira, Planner) with the same owners and dates.
