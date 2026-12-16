# <Project name>: shared project context

Written by <person>'s Claude on <date>, for <people> and anyone else working from this repo.

This repo is the **single source of truth** for <project>. <Names> agreed this on <date>. Read this file and `README.md` before you build anything or write any document.

## Who is who

| Person | Side | Role |
|---|---|---|
| [fill-in] | EDG | Project lead. Owns the client relationship, every email to the client and every upload to the client's site. |
| [fill-in] | EDG | Builds on <tenant or platform>. |
| [fill-in] | EDG | Director. Copy on every exchange with the client. |
| [fill-in] | Client | Main contact. |
| [fill-in] | Client | Holds <confidential source>. See rule 3. |

Two people with similar names: say so here and never use the short name for either.

## Standing rules

1. **<Lead> sends everything.** Claude drafts. <Lead> sends every email and uploads every file to the client. Nobody else sends to the client.
2. **Writing style for anything client-facing:** [fill-in spelling variant], short emails, no long dashes. Every list of changes names its document, for example "BRD" or "Build Spec Excel", never a bare "plan".
3. **<Source>'s data is confidential.** Never quote the figures in client material and never name them as the source: write "we heard from <role>". Their files stay inside EDG. In client documents, name the client's people by role.
4. **Credentials never go in this repo, a ticket, an email or a document.** They are entered in the platform connection screen only, through a secure channel. A local credentials file is never copied anywhere.
5. **Feedback from the review of the prototype is in scope** [adjust]. It is never labelled "may need a Change Request". That wording applies only to requests from outside the review.
6. **Ids are stable.** Requirement, function and task ids never get renumbered. When two versions of a workbook differ, merge row by row on the id.
7. **The client's working week is [fill-in].** Use that calendar for deadlines given to the client.
8. **Tracker:** <exact site>, project <KEY>. [Name the wrong sites too.]

## Decisions that change the build

Documents made before these dates may be behind them.

| Date | Decision | Effect |
|---|---|---|
| [date] | [what was decided and by whom] | [what in the build or documents changes; which items stay deployed; what must not happen] |

## Work in flight

- **<Person>'s Claude:** [what is being built, where, what is not shared yet].
- **<Person>'s Claude:** [what it can and cannot see, what it builds meanwhile].
- **Open dependency:** [what we wait for, from whom].

## Where the latest version of each document is

See `README.md`.
