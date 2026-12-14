"""Draft a Minutes-of-Meeting spec (for the EDG Word builder) from a meeting recorded by the Meeting Assistant app.

Usage:
  python mom_from_meeting_assistant.py --list                       # recent meetings with an analysis
  python mom_from_meeting_assistant.py --meeting latest --client "AKI" --out work/spec_mom_en.json
  python mom_from_meeting_assistant.py --meeting 2026-11-30_103005 --client "DTV" --type "Weekly status" --out ...
Options: --db <meetings.db> (default %USERPROFILE%\\Documents\\MeetingAssistant\\meetings.db), --tz "UAE (UTC+4)",
         --edg "Mohammad Najjar, ..." (EDG attendees, names as they should be printed)

Reads the database read-only. Uses the newest accepted analysis of the meeting: summary -> Purpose, chapters and
key points -> Discussion items, decisions -> Decisions, action items -> Action table, blockers and open questions ->
Open points. Anything the analysis marked uncertain, and every owner or date it did not hear, is written as a
[[fill-in]], so the final build refuses the file until a person has checked it against the recording.
Nothing is sent anywhere.
"""
import argparse
import datetime as dt
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
DEFAULT_DB = Path(os.path.expandvars(r"%USERPROFILE%\Documents\MeetingAssistant\meetings.db"))

LABELS = {
    "en": {"kind": "Minutes of Meeting", "purpose": "1. Purpose", "discussion": "2. Discussion Items",
           "key_points": "Key points", "decisions": "3. Decisions and Agreed Direction", "actions": "4. Action Items",
           "open": "5. Open Points", "action_head": ["#", "Action", "Owner", "ETA"],
           "open_head": ["#", "Point", "Type", "Status"], "blocker": "Blocker", "question": "Open question",
           "status_open": "Open", "tba": "To be agreed", "no_decisions": "No decisions were recorded.",
           "no_actions": "No action items were recorded.", "uncertain": "Uncertain in the recording: ",
           "corrections": "Please send corrections within two business days; after that these minutes are taken as agreed.",
           "m_title": "Meeting title", "m_date": "Date", "m_type": "Meeting type", "m_people": "Participants",
           "m_by": "Prepared by"},
    "ar": {"kind": "محضر اجتماع", "purpose": "1. الغرض", "discussion": "2. محاور النقاش",
           "key_points": "نقاط رئيسية", "decisions": "3. القرارات والتوجه المتفق عليه", "actions": "4. المهام",
           "open": "5. نقاط مفتوحة", "action_head": ["#", "المهمة", "المسؤول", "الموعد"],
           "open_head": ["#", "النقطة", "النوع", "الحالة"], "blocker": "عائق", "question": "سؤال مفتوح",
           "status_open": "مفتوح", "tba": "يُتفق عليه", "no_decisions": "لم تُسجَّل قرارات.",
           "no_actions": "لم تُسجَّل مهام.", "uncertain": "غير واضح في التسجيل: ",
           "corrections": "يرجى إرسال أي تصحيحات خلال يومي عمل، وبعدها يُعتبر هذا المحضر معتمداً.",
           "m_title": "عنوان الاجتماع", "m_date": "التاريخ", "m_type": "نوع الاجتماع", "m_people": "الحضور",
           "m_by": "أعدّه"},
}


def connect(db):
    if not Path(db).exists():
        sys.exit(f"Meeting Assistant database not found: {db}")
    return sqlite3.connect(f"file:{db}?mode=ro", uri=True)


def clean(s):
    s = re.sub(r"\[(UNCLEAR|MODELS DISAGREE)[^\]]*\]", lambda m: f"[[check: {m.group(0)[1:-1].lower()}]]", s or "")
    return re.sub(r"\s+", " ", s).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(DEFAULT_DB))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--meeting", default="latest")
    ap.add_argument("--client", default="[[Client]]")
    ap.add_argument("--type", default="[[Meeting type]]")
    ap.add_argument("--tz", default="[[time zone]]")
    ap.add_argument("--edg", default="[[EDG attendees]]")
    ap.add_argument("--lang", choices=["en", "ar"], help="default: Arabic when the analysis is mostly Arabic")
    ap.add_argument("--out", default="spec_mom.json")
    a = ap.parse_args()
    c = connect(a.db)
    c.row_factory = sqlite3.Row

    q = """select m.id, m.title, m.started_at, m.ended_at, m.duration_ms, s.id sid, s.json, s.created_at
           from meetings m join summaries s on s.meeting_id = m.id
           where s.status = 'accepted' order by m.started_at desc, s.id desc"""
    rows = c.execute(q).fetchall()
    if a.list:
        seen = set()
        for r in rows:
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            print(f"{r['id']}  {(r['title'] or '(no title)')[:60]:60}  {round((r['duration_ms'] or 0) / 60000)} min")
            if len(seen) >= 20:
                break
        return
    pick = [r for r in rows if a.meeting in ("latest", r["id"])]
    if not pick:
        sys.exit(f"No analysed meeting '{a.meeting}'. Use --list.")
    m = pick[0]
    j = json.loads(m["json"])

    start = dt.datetime.fromisoformat(m["started_at"])
    end = dt.datetime.fromisoformat(m["ended_at"]) if m["ended_at"] else None
    when = f"{start:%A, %d %B %Y}, {start:%H:%M}" + (f"-{end:%H:%M}" if end else "") + f" ({a.tz})"

    names = [r[0] for r in c.execute(
        "select distinct display_name from participants where meeting_id=? and display_name is not null", (m["id"],))]
    speakers = [r[0] for r in c.execute(
        "select distinct speaker from transcript_segments where meeting_id=? and speaker is not null", (m["id"],))]
    # names only: drop speaker placeholders and Teams caption/UI lines that the caption reader can pick up
    people = [n for n in dict.fromkeys(names + speakers) if n
              and not re.match(r"(?i)^(speaker \d+|unknown|me|remote|mic)$", n)
              and not re.search(r"(?i)caption|transcript|recording|meeting|\.{2,}|:", n)
              and len(n.split()) <= 4]
    edg_names = {x.strip().lower() for x in a.edg.split(",")}
    people = [n for n in people if n.strip().lower() not in edg_names]
    client_people = ", ".join(people) if people else "[[names]]"

    # language: Arabic when the analysis is mostly Arabic, unless --lang is given
    sample = (j.get("summary") or "") + " ".join(ch.get("summary", "") for ch in (j.get("chapters") or []))
    ar_share = len(re.findall(r"[؀-ۿ]", sample)) / max(1, len(re.findall(r"[A-Za-z؀-ۿ]", sample)))
    lang = a.lang or ("ar" if ar_share > 0.5 else "en")
    L = LABELS[lang]

    title = clean(m["title"]) or "[[Meeting title]]"
    blocks = [{"type": "heading", "text": L["purpose"]},
              {"type": "bullets", "items": [clean(j.get("summary")) or "[[Purpose]]"]},
              {"type": "heading", "text": L["discussion"]}]
    chapters = j.get("chapters") or []
    if chapters:
        for i, ch in enumerate(chapters, start=1):
            blocks.append({"type": "heading", "level": 2, "text": f"2.{i} {clean(ch.get('title'))}"})
            blocks.append({"type": "bullets", "items": [clean(ch.get("summary")) or "[[...]]"]})
    if j.get("key_points"):
        if chapters:
            blocks.append({"type": "heading", "level": 2, "text": f"2.{len(chapters) + 1} {L['key_points']}"})
        blocks.append({"type": "bullets", "items": [clean(k if isinstance(k, str) else k.get("text", "")) for k in j["key_points"]]})

    blocks.append({"type": "heading", "text": L["decisions"]})
    dec = [clean(d.get("text")) + ("" if d.get("status") in (None, "", "agreed", "confirmed") else f" [[status: {d.get('status')}]]")
           for d in j.get("decisions") or []]
    blocks.append({"type": "bullets", "items": dec or [L["no_decisions"]]})

    blocks.append({"type": "heading", "text": L["actions"]})
    acts = c.execute("select title, owner, due_date, due_text from action_items where summary_id=? order by id", (m["sid"],)).fetchall()
    if not acts:
        acts = [{"title": x.get("title"), "owner": x.get("owner"), "due_date": x.get("due_date"), "due_text": x.get("due_text")}
                for x in j.get("action_items") or []]
    arows = []
    for i, x in enumerate(acts, start=1):
        x = dict(x)
        eta = x.get("due_date") or x.get("due_text") or L["tba"]
        arows.append([str(i), clean(x.get("title")), clean(x.get("owner")) or "[[owner]]", clean(eta)])
    blocks.append({"type": "table", "head": L["action_head"], "widths": [0.5, 6, 2.2, 1.5],
                   "rows": arows or [["1", L["no_actions"], "", ""]]})

    opens = [(clean(b.get("text")), L["blocker"]) for b in j.get("blockers") or []] + \
            [(clean(o.get("text")), L["question"]) for o in j.get("open_questions") or []]
    if opens:
        blocks.append({"type": "heading", "text": L["open"]})
        blocks.append({"type": "table", "head": L["open_head"], "widths": [0.5, 6, 1.6, 1.5],
                       "rows": [[str(i), t, k, L["status_open"]] for i, (t, k) in enumerate(opens, start=1)]})
    unc = [clean(u if isinstance(u, str) else u.get("text", "")) for u in j.get("uncertainties") or []]
    if unc:
        blocks.append({"type": "callout", "tone": "red", "title": "[[Delete this box after checking the recording]]",
                       "text": L["uncertain"] + "; ".join(unc)})
    blocks.append({"type": "para", "italic": True, "size": 9, "text": L["corrections"]})

    base = title if not title.startswith("[[") else "Meeting"
    slug = re.sub(r"[^A-Za-z0-9]+", "_", f"{a.client}_{base}").strip("_")[:70] or "Meeting"
    spec = {
        "version": "1.0", "layout": "letterhead", "lang": lang, "dir": "auto",
        "kind": L["kind"], "title": f"{a.client}: {title}", "subtitle": a.type,
        "client": a.client, "date": f"{start:%d %B %Y}", "classification": "EXTERNAL",
        "meta": [[L["m_title"], title], [L["m_date"], when], [L["m_type"], a.type],
                 [L["m_people"], f"{a.client}: {client_people}. Easy Data Group: {a.edg}."],
                 [L["m_by"], "Easy Data Group"]],
        "out": f"{slug}_MoM_{start:%y%m%d}_{lang.upper()}.docx",
        "source": {"meeting_assistant_id": m["id"], "analysis_created": m["created_at"]},
        "blocks": blocks,
    }
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    fills = len(re.findall(r"\[\[[^\]]*\]\]", json.dumps(spec, ensure_ascii=False)))
    print(f"{m['id']} -> {a.out}: {len(chapters)} topics, {len(arows)} actions, {len(opens)} open points, {fills} fill-ins to check")


if __name__ == "__main__":
    main()
