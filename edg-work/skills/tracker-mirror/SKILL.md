---
name: tracker-mirror
description: "Keep the team's tracker (Jira, a plan, meeting action items) and the shared GitHub repo saying the same thing. Mirrors tickets as GitHub issues with owner and state labels and acceptance checkboxes (safe to re-run, no duplicates), turns the action items of a meeting recap into owned issues, writes a dated sync log of what changed in the tracker (comments, status changes, closures), and closes a ticket with evidence. Use when a project has a Jira board and a shared repo, when a new batch of tickets or a meeting produced work, or when someone asks what moved since yesterday. Triggers: انسخ التيكتات على غيت هب, اعمل ايشوز من الميتنغ, سجل التحديثات من جيرا, sync Jira and GitHub, mirror tickets, meeting actions to issues, sync log, close with evidence."
---

# Tracker mirror (Jira, plan and meetings to GitHub issues)

Two people and their Claude sessions work from one repo. If the tracker says "done" and the repo says "open", someone repeats work or reports the wrong thing to the client. This skill keeps one list, with owners, in both places.

Rule of the house: **tasks are GitHub issues, the tracker is mirrored, evidence goes where the work is.** Change it per project in the project's source-of-truth file (see `project-source-of-truth`).

## 1. Mirror tickets as issues

Input: a JSON file of tickets (`references/tickets.example.json`): key, plan id, title, labels, status, goal, deliverable, acceptance criteria.

```
python mirror_issues.py tickets.json --dry     # prints what would be created, calls nothing
python mirror_issues.py tickets.json           # creates labels and issues
python mirror_issues.py tickets.json --limit 5 # first five only (try a few before the whole list)
```

(`scripts/mirror_issues.py`; needs `gh auth status` to pass, except with `--dry`.)

How the issues look:
- Title: `[KEY] PLAN-ID: title`. A task with no ticket has no key and a `no-ticket` label.
- Body: **Status** (what is true now and what it waits on), **Goal**, **Deliverable**, **Acceptance criteria** as `- [ ]` checkboxes, **How to close**.
- Labels: one **state** (`remaining`, `verify` for built work the team checks against the criteria, `blocked` for waiting on something outside the team, `client-it` for the client's IT) and one **owner** label per person. Pick the owner from the project's who-is-who, never guess it.
- Re-running is safe: an issue is skipped when one with `[KEY]` in its title exists, open or closed.

Before the first real run: `--dry`, read the list with the person, then run with `--limit 3`, open the result, and only then the rest.

## 2. Meeting recap to owned issues

When a recap or transcript has action items:

1. List each action: owner (as said), what, due date (as said; "to be agreed" if none).
2. Split by side. Our actions become issues with the owner label. The **client's** actions become one issue each with `client-it` or `client` and the client person named by role if the project rules say so. Never assign a client person's action to ours.
3. Merge duplicates with open issues: comment on the existing issue instead of opening a second one.
4. Questions raised and not decided go into one issue "Open decisions after <meeting>", not into separate tasks.
5. Return a short list in the user's language: created, merged, and what needs a decision from the person.

Minutes for the client are a separate job: `client-mom`.

## 3. Sync log

Run when the tracker moved a lot (hourly or end of day, as the project agrees). One file per run, `jira-sync-log-<date>.md`, in the project's log folder:

- Counts first: comments added, status changes, tickets moved to Done.
- A table: ticket, change (from, to), who, time.
- Issues that must follow: close the issue when the ticket is Done and the evidence is on the issue; reopen it when the ticket went back.
- Anything that moved without evidence is listed as **no evidence**, not closed.

Commit message: `Jira sync log: <n> tickets to Done` or `Jira sync log of <date> (<n> comments, <n> status changes)`.

## 4. Close with evidence

1. Comment the evidence on the issue: what was done, how it was checked, the run id or screenshot name.
2. Tick each acceptance criterion that is true. Leave the others unticked and say why.
3. Move the tracker ticket, then close the issue. One person does all three, in that order.
4. No platform ids, internal versions or credentials in anything the client can see; the tracker may be client-visible.

## Rules

- Never delete issues or labels. Never rewrite a teammate's comment.
- Never put a credential, key or password in a ticket, issue or log.
- Pull before you work, then commit and push what you changed. No force-push.
- A ticket's id and key never get renumbered. If two lists disagree, merge row by row on the id.
- Dates for the client follow the client's working week (for example Sunday to Thursday); internal dates may differ.
- Do not post to the client's tracker site or reply on someone's behalf unless the person asked.

## Related

`teammate-replies` (read what teammates answered), `project-source-of-truth` (who owns what, standing rules), `client-mom` (minutes), `unifyapps-working-rules` (one tracker comment per round).
