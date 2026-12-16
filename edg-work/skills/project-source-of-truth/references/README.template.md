# <Project name>: single source of truth

This private repo is shared by <people> and by the Claude sessions that work for each of them. They agreed on <date> that it is the one place the project lives.

**Start here:** read `PROJECT_CONTEXT.md` for who is who, the standing rules and the decisions that change the build.

## How we work in this repo

1. **Tasks are GitHub issues.** Tracker tickets are mirrored by the `tracker-mirror` skill. Owner labels name the person; state labels are `remaining`, `verify`, `blocked`, `client-it`.
2. **Report progress where the work is.** Comment the evidence on the issue, tick its acceptance criteria, then close it. Update the tracker too.
3. **Pull before you work, then commit and push what you change.** Never force-push or rewrite history.
4. **Never commit credentials,** keys, passwords or `.env` files. See `PROJECT_CONTEXT.md`, rule 4.
5. **When two versions of a workbook differ,** merge them id by id, record the merge in the commit message, and keep the old file under its version number.
6. **Leave the platform tool's folder files alone** ([list them: guide, memory, caches, session state]). Only the owner's session writes them.

## What is where

| Folder | Whose | Holds |
|---|---|---|
| [fill-in] | [person] | [what] |

## Latest version of each document ([date])

| Document | Latest | Where | Note |
|---|---|---|---|
| [BRD] | [v1.1, date, who signed] | [path] | [what is still to do] |
| [Build Spec Excel] | [Two versions, to merge] | [paths] | [what each has] |

Not in this repo on purpose, and who holds it:
- [confidential material]
- Any credentials.
