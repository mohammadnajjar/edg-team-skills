"""Monthly timesheet from evidence: Claude Code sessions + calendar meetings (+ optional attendance), as a Zoho-ready
workbook. The rules are in ../references/method.md.

  python timesheet.py sessions --config timesheet_config.json --out sessions.csv
        Claude Code evidence only (per day and project: attended and literal minutes, spans, session ids).
  python timesheet.py build --config timesheet_config.json --meetings meetings.csv [--attendance attendance.csv] --out Timesheet.xlsx
        Full workbook: one sheet per week (Zoho rows x days, h:mm), Daily detail, Meetings, Claude sessions,
        Assumptions & flags.

Inputs
- config (see ../templates/timesheet_config.example.json): month, time zone offset, week start, weekend days,
  Zoho rows, folder -> project and meeting title -> project rules, excluded folders, the row that is filled up to
  attendance.
- meetings.csv: columns date (YYYY-MM-DD), start (HH:MM), end (HH:MM), title, show_as (Busy/Tentative/Free/...),
  optional status (Cancelled) and organiser. An Outlook desktop CSV export (Subject, Start Date, Start Time,
  End Date, End Time, Show time as) is read too.
- attendance.csv (optional): date, first_in (HH:MM), last_out (HH:MM), total (H:MM).
Only timestamps and folder names are read from transcripts; no prompt text is copied anywhere.
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
GAP_MIN, PAD_MIN, ATTEND_MIN = 15, 5, 30


# ----------------------------------------------------------------------------------------------- config / helpers
def load_config(p):
    c = json.loads(Path(p).read_text(encoding="utf-8"))
    c.setdefault("utc_offset_hours", 4)
    c.setdefault("week_start", "Sun")
    c.setdefault("weekend", ["Fri", "Sat"])
    c.setdefault("claude_projects_dir", str(Path.home() / ".claude" / "projects"))
    c.setdefault("exclude_folders", [])
    c.setdefault("folder_rules", [])
    c.setdefault("meeting_rules", [])
    c.setdefault("long_day_hours", 14)
    y, m = map(int, c["month"].split("-"))
    c["_first"] = dt.date(y, m, 1)
    c["_last"] = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
    c["_tz"] = dt.timezone(dt.timedelta(hours=c["utc_offset_hours"]))
    c["_rows"] = {r["key"]: r for r in c["rows"]}
    return c


def hm(minutes):
    minutes = int(round(minutes))
    return f"{minutes // 60}:{minutes % 60:02d}" if minutes else ""


def first_match(rules, text):
    for r in rules:
        if re.search(r["pattern"], text, re.I):
            return r["key"]
    return None


def day_range(c):
    d = c["_first"]
    while d <= c["_last"]:
        yield d
        d += dt.timedelta(days=1)


# ----------------------------------------------------------------------------------------------- Claude sessions
MACHINE_TEXT = ("Caveat:", "This session is being continued", "[Request interrupted", "Continue from where you left off")


def human_prompt(rec):
    """True only for text a person typed or pasted. Excludes tool results, slash-command echoes, background task
    notifications (<task-notification>), system reminders, context-continuation summaries and interrupt markers."""
    if rec.get("type") != "user" or rec.get("isMeta") or rec.get("isSidechain") or rec.get("isCompactSummary") \
            or rec.get("toolUseResult") is not None:
        return False
    content = (rec.get("message") or {}).get("content")
    if isinstance(content, list):
        if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in content):
            return False
        content = " ".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")
    if not isinstance(content, str):
        return False
    t = content.lstrip()
    if not t or t.startswith(MACHINE_TEXT):
        return False
    if t.startswith("<") and not t.startswith(("<pasted_content", "<bash-input")):
        return False       # <task-notification>, <command-...>, <local-command-...>, <system-reminder>, ...
    return True


def read_sessions(c):
    """-> {(date, key): {"stamps": [datetime], "prompts": [datetime], "sessions": set, "folders": set}}"""
    root = Path(c["claude_projects_dir"])
    lo = dt.datetime.combine(c["_first"] - dt.timedelta(days=1), dt.time(), dt.timezone.utc)
    hi = dt.datetime.combine(c["_last"] + dt.timedelta(days=2), dt.time(), dt.timezone.utc)
    months = {f"{d:%Y-%m}" for d in (lo.date(), c["_first"], hi.date())}
    ev = defaultdict(lambda: {"stamps": [], "prompts": [], "sessions": set(), "folders": set()})
    unmapped = defaultdict(int)
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        name = folder.name
        if any(re.search(x, name, re.I) for x in c["exclude_folders"]):
            continue
        key = first_match(c["folder_rules"], name) or c.get("default_key")
        for f in folder.glob("*.jsonl"):          # top level only: subagent transcripts are counted via the parent
            with open(f, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if '"timestamp"' not in line or not any(f'"{mo}' in line for mo in months):
                        continue
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        continue
                    ts = rec.get("timestamp")
                    if not ts or rec.get("type") not in ("user", "assistant") or rec.get("isSidechain"):
                        continue
                    t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    if not (lo <= t < hi):
                        continue
                    if key is None:
                        unmapped[name] += 1
                        continue
                    local = t.astimezone(c["_tz"])
                    e = ev[(local.date(), key)]
                    e["stamps"].append(local)
                    e["sessions"].add(f.stem[:8])
                    e["folders"].add(name)
                    if human_prompt(rec):
                        e["prompts"].append(local)
    return ev, unmapped


def spans(stamps):
    stamps = sorted(stamps)
    out = []
    for t in stamps:
        if out and (t - out[-1][1]).total_seconds() <= GAP_MIN * 60:
            out[-1][1] = t
        else:
            out.append([t, t])
    return [(a, b + dt.timedelta(minutes=PAD_MIN)) for a, b in out]


def attended(stamps, prompts):
    prompts = sorted(prompts)
    keep, j, last = [], 0, None
    for t in sorted(stamps):
        while j < len(prompts) and prompts[j] <= t:
            last = prompts[j]
            j += 1
        if last is not None and (t - last).total_seconds() <= ATTEND_MIN * 60:
            keep.append(t)
    return keep


def minute_set(sp, day):
    start = dt.datetime.combine(day, dt.time(), sp[0][0].tzinfo) if sp else None
    s = set()
    for a, b in sp:
        lo_m = int((a - start).total_seconds() // 60)
        hi_m = -int(-(b - start).total_seconds() // 60)          # ceil: a span that ends mid-minute keeps that minute
        for m in range(lo_m, hi_m):
            if 0 <= m < 1440:
                s.add(m)
    return s


def session_evidence(c):
    ev, unmapped = read_sessions(c)
    rows = {}
    for (day, key), e in ev.items():
        if not (c["_first"] <= day <= c["_last"]):
            continue
        lit = spans(e["stamps"])
        att = spans(attended(e["stamps"], e["prompts"]))
        rows[(day, key)] = {
            "literal": lit, "attended": att, "minutes": minute_set(att, day),
            "literal_min": sum(len(minute_set([s], day)) for s in lit),
            "sessions": sorted(e["sessions"]), "folders": sorted(e["folders"]),
        }
    return rows, unmapped


# ----------------------------------------------------------------------------------------------- meetings / attendance
def read_meetings(path, c):
    out = []
    if not path:
        return out
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            r = {k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
            date = r.get("date") or r.get("start date")
            start, end = r.get("start") or r.get("start time"), r.get("end") or r.get("end time")
            title = r.get("title") or r.get("subject") or ""
            show = (r.get("show_as") or r.get("show time as") or "Busy").strip()
            show = {"2": "Busy", "1": "Tentative", "0": "Free", "3": "Out of office"}.get(show, show)
            status = r.get("status", "")
            try:
                d = dt.date.fromisoformat(date) if re.match(r"\d{4}-", date) else dt.datetime.strptime(date, "%m/%d/%Y").date()
                t0 = dt.datetime.strptime(start[:8].strip(), "%H:%M" if len(start.strip()) <= 5 else "%I:%M:%S %p" if "M" in start.upper() else "%H:%M:%S").time()
                t1 = dt.datetime.strptime(end[:8].strip(), "%H:%M" if len(end.strip()) <= 5 else "%I:%M:%S %p" if "M" in end.upper() else "%H:%M:%S").time()
            except (ValueError, TypeError):
                continue
            if not (c["_first"] <= d <= c["_last"]):
                continue
            cancelled = bool(re.search(r"cancel|abgesagt|canceled", status + " " + title, re.I))
            counted = show.lower() == "busy" and not cancelled
            key = first_match(c["meeting_rules"], title) or c.get("default_meeting_key")
            out.append({"date": d, "start": t0, "end": t1, "title": title, "show_as": show,
                        "organiser": r.get("organiser") or r.get("organizer") or "", "counted": counted and key is not None,
                        "key": key, "why": ("Busy - counted" if counted and key else "no project rule" if counted else
                                            "cancelled" if cancelled else f"{show} - not counted")})
    return out


def read_attendance(path):
    out = {}
    if not path:
        return out
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            try:
                h, m = (r.get("total") or "0:0").split(":")[:2]
                out[dt.date.fromisoformat(r["date"].strip())] = {"in": r.get("first_in", ""), "out": r.get("last_out", ""),
                                                                 "total": int(h) * 60 + int(m)}
            except (ValueError, KeyError):
                continue
    return out


# ----------------------------------------------------------------------------------------------- allocation
def allocate(c, sess, meetings, attendance):
    """Every minute counted once: meeting minutes to the meeting's project, Claude-only minutes split equally."""
    per_day, flags = {}, []
    by_day_m = defaultdict(list)
    for m in meetings:
        if m["counted"]:
            by_day_m[m["date"]].append(m)
    for day in day_range(c):
        meet_min = defaultdict(set)
        for m in by_day_m[day]:
            a = m["start"].hour * 60 + m["start"].minute
            b = m["end"].hour * 60 + m["end"].minute or 1440
            meet_min[m["key"]].update(range(a, b))
        claude_min = {k: v["minutes"] for (d, k), v in sess.items() if d == day}
        alloc = defaultdict(float)
        for minute in range(1440):
            mk = [k for k, s in meet_min.items() if minute in s]
            if mk:
                for k in mk:
                    alloc[k] += 1 / len(mk)
                continue
            ck = [k for k, s in claude_min.items() if minute in s]
            for k in ck:
                alloc[k] += 1 / len(ck)
        # overlaps of different projects' meetings
        ms = by_day_m[day]
        for i in range(len(ms)):
            for j in range(i + 1, len(ms)):
                x, y = ms[i], ms[j]
                if x["key"] != y["key"] and x["start"] < y["end"] and y["start"] < x["end"]:
                    flags.append((f"{day:%d %b} {max(x['start'], y['start']):%H:%M}",
                                  f"Two Busy meetings of different projects at the same time ({x['key']} + {y['key']}); time split. Which one was attended?"))
        evidence = {k: v for k, v in alloc.items() if v >= 0.5}
        total = sum(evidence.values())
        if total > c["long_day_hours"] * 60:
            flags.append((f"{day:%d %b %a}", f"Evidence {hm(total)} > {c['long_day_hours']} h (parallel or overnight work). Check against attendance."))
        if total and day.strftime("%a") in c["weekend"]:
            flags.append((f"{day:%d %b %a}", f"Weekend work: {hm(total)}. Confirm it is logged as a working day."))
        logged = dict(evidence)
        att = attendance.get(day)
        fill = c.get("fill_key")
        if att and fill:
            others = {k: v for k, v in evidence.items() if k != fill}
            s_others = sum(others.values())
            if s_others > att["total"]:
                f = att["total"] / s_others
                others = {k: v * f for k, v in others.items()}
                s_others = att["total"]
            logged = {**others, fill: max(0, att["total"] - s_others)}
        per_day[day] = {"evidence": evidence, "logged": logged, "attendance": att}
    return per_day, flags


def zoho_row(c, key):
    r = c["_rows"].get(key) or c["_rows"].get(c.get("into_row", {}).get(key, ""))
    return r


# ----------------------------------------------------------------------------------------------- workbook
def write_workbook(c, per_day, sess, meetings, flags, unmapped, out):
    import openpyxl
    from openpyxl.comments import Comment
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    navy = PatternFill("solid", fgColor="1F2A5C")
    white = Font(bold=True, color="FFFFFF")
    into = c.get("into_row", {})        # project key -> zoho row key it is logged under (with a cell comment)

    def head(ws, row, values):
        for i, v in enumerate(values, start=1):
            cell = ws.cell(row=row, column=i, value=v)
            cell.font, cell.fill = white, navy
            cell.alignment = Alignment(wrap_text=True, vertical="center")

    order = [r["key"] for r in c["rows"]]
    starts = {"Sun": 6, "Mon": 0, "Sat": 5}[c["week_start"]]
    d = c["_first"]
    weeks = []
    while d <= c["_last"]:
        end = d
        while end < c["_last"] and (end + dt.timedelta(days=1)).weekday() != starts:
            end += dt.timedelta(days=1)
        weeks.append((d, end))
        d = end + dt.timedelta(days=1)

    for w0, w1 in weeks:
        days = [w0 + dt.timedelta(days=i) for i in range((w1 - w0).days + 1)]
        ws = wb.create_sheet(f"{w0:%d}-{w1:%d %b}")
        ws.cell(row=1, column=1, value=f"INTERNAL - {c.get('system', 'Zoho People')} - logged hours (h:mm)").font = Font(bold=True)
        head(ws, 3, ["S.No", "Client Name", "Project Name", "Job Name"] + [f"{x:%b %d %a}" for x in days] + ["Total"])
        for i, rk in enumerate(order, start=1):
            r = c["_rows"][rk]
            ws.append([i, r["client"], r["project"], r["job"]])
            tot = 0
            for j, day in enumerate(days):
                pd_ = per_day.get(day, {}).get("logged", {})
                own = pd_.get(rk, 0)
                inner = {k: v for k, v in pd_.items() if into.get(k) == rk}
                val = own + sum(inner.values())
                tot += val
                cell = ws.cell(row=3 + i, column=5 + j, value=hm(val))
                if inner:
                    cell.comment = Comment("; ".join(f"{k} {hm(v)}" for k, v in inner.items() if v >= 1) +
                                           (f"; {rk} {hm(own)}" if own >= 1 else ""), "timesheet")
            ws.cell(row=3 + i, column=5 + len(days), value=hm(tot)).font = Font(bold=True)
        for col, wdt in zip("ABCD", (6, 26, 22, 26)):
            ws.column_dimensions[col].width = wdt

    ws = wb.create_sheet("Daily detail")
    head(ws, 1, ["Date", "Day", "Project key", "Zoho row", "Evidence (h:mm)", "Logged (h:mm)", "Attendance",
                 "Meetings counted", "Claude spans (attended)", "Sessions"])
    for day in day_range(c):
        pdd = per_day[day]
        att = pdd["attendance"]
        keys = sorted(set(pdd["evidence"]) | set(pdd["logged"]))
        for k in keys:
            zr = zoho_row(c, k) or {}
            ms = [f"{m['start']:%H:%M}-{m['end']:%H:%M} {m['title']}" for m in meetings if m["date"] == day and m["key"] == k and m["counted"]]
            s = sess.get((day, k))
            ws.append([day.isoformat(), f"{day:%a}", k, " | ".join(filter(None, [zr.get("client"), zr.get("project")])) or "(not logged)",
                       hm(pdd["evidence"].get(k, 0)), hm(pdd["logged"].get(k, 0)),
                       f"{att['in']}-{att['out']} ({hm(att['total'])})" if att else "",
                       "; ".join(ms), ", ".join(f"{a:%H:%M}-{b:%H:%M}" for a, b in (s["attended"] if s else [])),
                       ", ".join(s["sessions"]) if s else ""])

    ws = wb.create_sheet("Meetings")
    head(ws, 1, ["Date", "Day", "Start", "End", "Duration", "Title", "Organiser", "Show as", "Counted?", "Project key"])
    for m in sorted(meetings, key=lambda m: (m["date"], m["start"])):
        dur = (dt.datetime.combine(m["date"], m["end"]) - dt.datetime.combine(m["date"], m["start"])).seconds // 60
        ws.append([m["date"].isoformat(), f"{m['date']:%a}", f"{m['start']:%H:%M}", f"{m['end']:%H:%M}", hm(dur),
                   m["title"], m["organiser"], m["show_as"], m["why"], m["key"] or ""])

    ws = wb.create_sheet("Claude sessions")
    head(ws, 1, ["Date", "Day", "Project key", "Attended spans", "Attended min", "Literal spans", "Literal min", "Folders", "Session ids"])
    for (day, k), s in sorted(sess.items(), key=lambda x: (x[0][0], x[0][1])):
        ws.append([day.isoformat(), f"{day:%a}", k, ", ".join(f"{a:%H:%M}-{b:%H:%M}" for a, b in s["attended"]), len(s["minutes"]),
                   ", ".join(f"{a:%H:%M}-{b:%H:%M}" for a, b in s["literal"]), s["literal_min"],
                   ", ".join(s["folders"]), ", ".join(s["sessions"])])

    ws = wb.create_sheet("Assumptions & flags")
    lines = [("SOURCES", ""),
             ("Claude Code", f"Transcripts under {c['claude_projects_dir']} (top-level session files; subagents counted through the parent). Timestamps only."),
             ("Meetings", c.get("meetings_source", "Calendar export (CSV).")),
             ("Time zone", f"UTC{c['utc_offset_hours']:+g}"),
             ("RULES", ""),
             ("Literal", f"Per project per day: merge timestamps, gap > {GAP_MIN} min ends a span, +{PAD_MIN} min per span, parallel sessions counted once."),
             ("Attended (used)", f"Same, but a timestamp counts only if a person typed a prompt in that project within the previous {ATTEND_MIN} min (unattended runs do not count)."),
             ("Meetings vs Claude", "Each minute counted once: meeting minutes to the meeting's project; Claude-only minutes split equally between active projects."),
             ("Meeting counting", "Busy = counted. Tentative, Free, Out of office and cancelled = not counted."),
             ("Attendance fit", f"Logged day = attendance total; other rows keep their evidence (scaled down if above attendance); '{c.get('fill_key', '-')}' gets the rest." if c.get("fill_key") else "No attendance fit: logged = evidence."),
             ("Floor, not ceiling", "Evidence misses work outside Claude and meetings (chats, Jira, builder by hand, reading, calls)."),
             ("MAPPING", "")]
    lines += [(r["key"], f"{r['client']} | {r['project']} | {r['job']}") for r in c["rows"]]
    lines += [(k, f"logged inside row '{v}' (cell comment names it)") for k, v in into.items()]
    if unmapped:
        lines.append(("Unmapped folders", "; ".join(f"{k} ({n})" for k, n in sorted(unmapped.items(), key=lambda x: -x[1])[:15])))
    lines.append(("FLAGS", ""))
    lines += flags
    for a, b in lines:
        ws.append([a, b])
        if b == "":
            ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 140
    wb.save(out)


# ----------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["sessions", "build"])
    ap.add_argument("--config", required=True)
    ap.add_argument("--meetings")
    ap.add_argument("--attendance")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    c = load_config(a.config)
    sess, unmapped = session_evidence(c)
    if a.command == "sessions":
        with open(a.out, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["date", "project", "attended_min", "literal_min", "attended_spans", "sessions", "folders"])
            for (day, k), s in sorted(sess.items(), key=lambda x: (x[0][0], x[0][1])):
                w.writerow([day.isoformat(), k, len(s["minutes"]), s["literal_min"],
                            " ".join(f"{x:%H:%M}-{y:%H:%M}" for x, y in s["attended"]), " ".join(s["sessions"]), " ".join(s["folders"])])
        print(f"{len(sess)} project-days -> {a.out}; unmapped folders: {len(unmapped)}")
        return
    meetings = read_meetings(a.meetings, c)
    attendance = read_attendance(a.attendance)
    per_day, flags = allocate(c, sess, meetings, attendance)
    write_workbook(c, per_day, sess, meetings, flags, unmapped, a.out)
    tot = defaultdict(float)
    for v in per_day.values():
        for k, m in v["logged"].items():
            tot[k] += m
    print(f"-> {a.out}: {len(sess)} project-days, {sum(1 for m in meetings if m['counted'])} meetings counted, {len(flags)} flags")
    for k, m in sorted(tot.items(), key=lambda x: -x[1]):
        print(f"   {k:14} {hm(m)}")


if __name__ == "__main__":
    main()
