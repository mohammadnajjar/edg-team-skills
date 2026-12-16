"""Mirror a list of tracker tickets (Jira, plan tasks, meeting actions) as GitHub issues.

Usage:
  python mirror_issues.py <tickets.json> [--dry] [--limit N]

  --dry      print what would be created; calls nothing (no gh, no network)
  --limit N  create at most N issues in this run (default: all)

Needs the GitHub CLI (`gh auth status` must pass) unless --dry.

tickets.json
{
  "repo": "owner/name",
  "tracker_url": "https://your-site.atlassian.net/browse/",        (optional)
  "labels": { "remaining": ["0e8a16", "Work still to do"], ... },   (name: [hex colour, description])
  "tickets": [
    { "key": "PROJ-12",                       (tracker key; "" or missing for work with no ticket)
      "id": "ENV-06",                         (plan id, optional)
      "title": "Short title",
      "labels": ["remaining", "owner-name"],
      "status": "What is true now, and what it waits on.",
      "goal": "...", "deliverable": "...",    (optional)
      "acceptance": ["Criterion 1", "Criterion 2"],
      "extra": "Any other section text (optional)" }
  ]
}

Safe to re-run: an issue is skipped when an open or closed issue already has "[KEY]" in its title
(or, for a ticket with no key, the same title). Labels are created with --force, so re-running only
refreshes colour and description. Nothing is ever deleted or edited here.
"""
import json
import subprocess
import sys


def run(args, inp=None):
    r = subprocess.run(args, input=inp, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, (r.stdout + r.stderr).strip()


def issue_title(t):
    key = t.get("key") or ""
    pid = t.get("id") or ""
    head = f"[{key}] " if key else ""
    mid = f"{pid}: " if pid else ""
    return f"{head}{mid}{t['title']}"


def issue_body(t, tracker_url):
    out = []
    if t.get("key") and tracker_url:
        plan = f" (plan task {t['id']})" if t.get("id") else ""
        out.append(f"Tracker: [{t['key']}]({tracker_url}{t['key']}){plan}\n")
    out.append(f"## Status\n{t.get('status', '')}\n")
    if t.get("goal"):
        out.append(f"## Goal\n{t['goal']}\n")
    if t.get("deliverable"):
        out.append(f"## Deliverable\n{t['deliverable']}\n")
    if t.get("extra"):
        out.append(f"{t['extra']}\n")
    if t.get("acceptance"):
        out.append("## Acceptance criteria\n" + "\n".join(f"- [ ] {a}" for a in t["acceptance"]) + "\n")
    out.append("## How to close\nTick each criterion, comment the evidence here, move the tracker ticket, then close this issue.\n")
    return "\n".join(out)


def existing_titles(repo):
    code, out = run(["gh", "issue", "list", "-R", repo, "--state", "all", "--limit", "2000", "--json", "number,title"])
    if code != 0:
        sys.exit(f"gh issue list failed: {out}")
    return [i["title"] for i in json.loads(out)]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])
        args = [a for a in args if a != str(limit)]
    if not args:
        sys.exit(__doc__)
    spec = json.load(open(args[0], encoding="utf-8"))
    repo = spec["repo"]
    tracker_url = spec.get("tracker_url", "")
    titles = [] if dry else existing_titles(repo)

    if not dry:
        for name, (colour, desc) in spec.get("labels", {}).items():
            run(["gh", "label", "create", name, "-R", repo, "--color", colour, "--description", desc, "--force"])

    made = skipped = 0
    for t in spec["tickets"]:
        title = issue_title(t)
        key = t.get("key") or ""
        dup = any((f"[{key}]" in x) if key else (x == title) for x in titles)
        if dup:
            skipped += 1
            print(f"SKIP  {title}  (already exists)")
            continue
        if limit is not None and made >= limit:
            print(f"STOP  limit {limit} reached")
            break
        body = issue_body(t, tracker_url)
        labels = t.get("labels", [])
        if dry:
            print(f"DRY   {title}  labels={labels}  body={len(body)} chars")
            made += 1
            continue
        cmd = ["gh", "issue", "create", "-R", repo, "--title", title, "--body-file", "-"]
        for label in labels:
            cmd += ["--label", label]
        code, out = run(cmd, body)
        print(f"{'OK  ' if code == 0 else 'FAIL'}  {title}  {out.splitlines()[-1] if out else ''}")
        if code == 0:
            made += 1
            titles.append(title)
    print(f"{'would create' if dry else 'created'} {made}, skipped {skipped}")


if __name__ == "__main__":
    main()
