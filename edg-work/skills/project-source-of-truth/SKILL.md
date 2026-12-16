---
name: project-source-of-truth
description: "Set up and keep current the one shared context file of a delivery project that several people and their Claude sessions work in: who is who (our side and the client's), the standing rules (who sends to the client, writing style, confidential sources, credentials, stable ids, working week, tracker site), a dated table of decisions that change the build, work in flight, and where the latest version of each document lives. Use at the start of a project repo, when a second person or Claude joins, when a decision changes the build, when two versions of a document disagree, or when a Claude session asks what the rules are. Triggers: اعمل ملف سياق للمشروع, مين مين بالمشروع, القواعد الثابتة, القرارات اللي غيرت البناء, آخر نسخة من المستند, project context, source of truth, standing rules, who sends to the client, onboard a teammate's Claude."
---

# Project source of truth (PROJECT_CONTEXT.md and README)

When two people and two Claude sessions build one project, the repo has to answer four questions for a newcomer in two minutes: **who is who, what are the rules, what was decided, where is the latest file.** Without it, one Claude emails the client, another quotes a confidential figure, and a third builds on a spec that a decision already replaced.

Two files at the repo root:

| File | Answers | Template |
|---|---|---|
| `PROJECT_CONTEXT.md` | Who is who, standing rules, decisions that change the build, work in flight | `references/PROJECT_CONTEXT.template.md` |
| `README.md` | How we work here, what is where, the latest version of each document | `references/README.template.md` |

Every Claude session in the repo reads both before it builds or writes anything.

## Set up (new project)

1. Ask for the facts you cannot find: the people on both sides and their roles, who talks to the client, the client's working week, the tracker site and project key, the tenants or environments, what is confidential and who holds it.
2. Fill both templates. Leave `[fill-in]` where a fact is not known; never invent a name, role or date.
3. Put the credentials rule in the standing rules, word for word as in the template.
4. Tell the person what you could not fill, as a short list of questions.
5. Commit with a message that says what you added. Do not push unless asked.

## Keep it current

- **A decision changes the build** → add one row to the decisions table: date, decision, effect (what in the build or documents it changes). Say which documents are now behind it and add them to "work in flight" or the README table. Same day.
- **Two versions of a workbook or document differ** → merge row by row on the stable id, record the merge in the commit message, and keep the old file under its version number. Never replace one file with the other.
- **A document is superseded** → update the README table (latest, where, note). Do not delete the old one.
- **A rule is flagged as conflicting** (for example with a signed document) → flag it once to the lead, then follow the lead's decision and record it in the decisions table.
- **Dates:** write absolute dates (`11 Dec 2026`), never "yesterday".

## Standing rules every project needs (decide them with the lead on day one)

1. **Who sends.** One named person sends every email and uploads every file to the client. Claude drafts. Others do not send either.
2. **Writing style for client-facing text.** Spelling variant, length, punctuation habits (for example no long dashes), and that every list of changes names its document ("BRD", "Build Spec Excel"), never "the plan".
3. **Confidential sources.** If a client person shared data with us only, say so: never quote the figures in client material, never name the person as the source ("we heard from <role>"), keep the files inside EDG. In client documents name the client's people by role.
4. **Credentials.** Never in the repo, a ticket, an email or a document. Entered in the platform connection screen only, through a secure channel. A local credentials file is never copied anywhere.
5. **Stable ids.** Requirement, function and task ids are never renumbered. Merge by id.
6. **The client's working week** for every date given to the client. Internal dates may use ours.
7. **Tracker site and key.** Name the exact site and project; similar sites exist and the wrong one has been used.
8. **What counts as in scope.** The wording to use for feedback that is already a requirement, and the only cases that are called a change request.
9. **Environments.** The real list (for example build and UAT on one tenant, production on another), and what a document that lists a different number means.
10. **Do not touch** the platform tool's own folders (generated memory, caches, session state) from another session: only the owner's session writes them.

## Boundaries

- This is the **project's** shared memory. The platform tool keeps its own solution memory (decisions, errors, notes); do not copy it here, link to it.
- Kick-off documents, sprint reports and client minutes are separate deliverables (`client-mom`, the kick-off and report skills).
- Never put real credentials, personal data beyond names and roles, or the client's confidential figures in these files.

## Related

`tracker-mirror` (tickets and issues), `teammate-replies` (reading answers), agent `deliverable-rules-reviewer` (checks drafts against the standing rules).
