---
name: unifyapps-delivery
description: Playbook for delivering a client demo or solution on UnifyApps with the UnifyApps Headless (Nebula) plugin, from build to live links: how to split work across builder agents, load data, wire sign-in, publish and prove each app signed out, and avoid the platform traps we already hit. Use when a project builds or changes UnifyApps apps, code apps, automations, objects or AI agents, when planning waves of work, before publishing, or when someone asks "how do we finish this on UnifyApps", "اشتغل على يونيفاي", "انشر التطبيقات", "كمل المشروع على المنصة".
---

# UnifyApps delivery playbook

This skill sits on top of the UnifyApps Headless plugin (`ua`). It does not replace `ua-change`; it says how to run a whole delivery with it, quickly and without repeating our mistakes. Lessons with evidence are in `references/lessons.md`; platform facts that differ from what the plugin's skills say are in `references/platform-facts.md`.

## 1. Before the first write

1. Confirm the folder is bound: `node "<plugin>/scripts/nebula.mjs" solution context --json`. A folder that holds `.git` is refused by `solution open`; use `--override-folder` instead of moving `.git` out (checked in `scripts/workspace/workspace-layout.mjs`, `occupiedFolders`).
2. Open a tracker file in the project root, `PROGRESS.md`: one table row per task with status, then a dated log line after every step. It is the resume point when a session breaks. Template: `references/progress-template.md`.
3. Write down the person's standing decisions and rules in solution memory (`memory remember decisions "..."`), never in chat only.
4. Credentials: test passwords live in one file (for example `seed/LOCAL_LOGINS.md`). Never read it into the conversation, never put values in prompts, docs or chat. Scripts may read it and print counts or true/false only. Copy it by file operation when a pack needs it.

## 2. Plan the work in waves

- One wave = one batch of pieces that wait on nothing. Start every piece of a wave at once, in the background.
- One builder per code app branch at a time (Code Builder holds the branch). Five apps, five agents, never two on the same app.
- Data loads, bulk record edits and anything over 10 items run from the main session with `tool-calls.mjs` (builders may not run it). Dry run first, show counts, then apply.
- Schema changes (new fields) go to `fde-agent` before the app agents that write them; tell the app agents the exact field name.
- Every brief stands alone: tenant, ids, live version and head, checkout path, work folder, what earlier waves did (point at their work folders), what not to touch, "push, do not publish".

## 3. The release gate (every app, every wave)

1. Builder pushes to main and reports head sha with a read-back (`get_code_app`).
2. Main session reviews the report for visible real names, real vendor names, invented legal text, and changes to the hero story. Send small fixes back to the same builder before publishing.
3. Publish one app (`publish_code_app`).
4. Prove it signed out with the Playwright MCP (it is not signed in to the tenant; the Chrome extension usually is and gives false passes):
   - page loads, no page errors, no reload loop (count main-frame navigations);
   - platform calls go to `/api-endpoint/external/workflow/execute/node` and answer 200;
   - a wrong secret on a fake or low-value id is refused by the automation (read the response body: `ok:false`), not by an offline fallback.
5. Only then publish the rest of the wave, and repeat the probe per app.
6. Record `task update --done ... --read-back` and a PROGRESS.md log line.

Script for steps 4: `references/signed-out-probe.md`.

## 4. Things that must be true for a public code app

- `security` is `PUBLIC` in the app settings (`update_code_app_settings`). Unset security makes the SDK call the internal `/api/` path, which answers 401 to visitors, and the SDK reloads the page on every 401 (a loop).
- Sign-in goes through callable automations (one per role). Secrets are salted SHA-256 (`salt + secret`) compared in the automation; apps never read hash fields. Lock an id after 5 failures in 15 minutes. Turn off node and variable logging on those automations so run history holds no secrets.
- A refused call (401/403) is a refusal, never "offline". Fall back to built-in demo data only on network errors, timeouts and 5xx.
- Every UI piece nobody can sign in to look at is wrapped in an error boundary with null guards, so one failure hides that piece, not the screen.

## 5. Proof that counts

- "Done" means seen: a read-back for platform writes, a signed-out probe for apps, and a signed-in walk by the person for screens behind sign-in. Say plainly which of the three you have.
- When auto mode refuses reading test secrets, hand the signed-in checks to the person with a short checklist; do not work around it.

## 6. Finish

- Update the team page or demo pack, HANDOFF.md and solution memory.
- If git was moved out, put it back last, commit on a branch, scan staged files for credentials and other clients' captures before pushing: `git diff --cached | grep -inE "password|token|secret|PRIVATE KEY|@gmail"` must print nothing, and screenshots must show only this client.

## References

- `references/method.md`: the method that worked across all six UnifyApps projects (prototype gate, built vs proven, hero regression, reset chain, prompt rules, reusable assets).
- `references/lessons.md`: what went wrong and the fix, with evidence, across all projects.
- `references/platform-facts.md`: formats and limits (schedule `triggerAt`, fetch caps, date types, translation gate, line endings).
- `references/signed-out-probe.md`: the Playwright probe code.
- `references/progress-template.md`: PROGRESS.md layout.
- `references/docs-gaps.md`: what the public docs cover that the plugin does not.

Related skills in this pack: `unifyapps-working-rules` (UAT only, publish rules), `unifyapps-automations` (automation design), `unifyapps-build-notes` (MyDV page and automation behaviours), `nebula-setup` (install, repair and privacy).
