# The method that worked across projects

Distilled from Nestle Waters, Riyadh Chamber, GCL Fleet, SCA, Fatoora and Water Company.

## Before spending credits
1. Answer the open decisions first (who delivers, which tenant, reuse, approval chain). (Fleet)
2. Build the whole system as one HTML prototype and get it approved; then hand Code Builder small single-screen exports (under 15 KB) plus `theme.json`. (Riyadh, Fleet)
3. Numbered plan files with a measurable "done when" gate per phase; plans and prompts in English, app and chat in the client's language. (Riyadh, Nestle)

## While building
- **Built is not proven.** Keep two states: built (saved/deployed) and proven (run as the real role and read back). Tick only proven. Story-run logs hold the proof. (Nestle, Fleet)
- **One full path first.** Prove one end-to-end path with real in-app logins before building the other screens. (Fleet)
- **Hero regression.** One hero route or order with fixed totals is checked after every change. (Nestle)
- **Reset chain.** A script that returns data to a known start state between tests and before demos. (Nestle)
- **Keep the builder busy.** Queue the next prompt before the current one ends; parallel builders on independent pieces. (Nestle, Water Company)
- **Copy what works.** "Copy the structure of automation X" and copying working automations beat fresh builds. (SCA, Fleet)
- **Credit log.** Log cost per chat (Code Builder's Trace tab shows it); objects plus seed took about 30 minutes for $11.76, Code Builder chats cost $16-17 each. (Fleet, Riyadh)
- **Generated trackers.** `build_tracker.py` / `tasks.py` generate the task list (and GitHub issues); `prototype_checklist.py` crawls the prototype into a checklist. (Fleet, Riyadh)

## Prompt rules for Code Builder and Copilot
- Prefix every message with phase and screen; one screen group per chat; at most 3 screens per prompt and 3 fix messages.
- Give real ids for automations, objects and fields; never let it invent them.
- Say what it must not do (no logins, no seed writes, no automations).
- Read its Groovy before deploying.

## Reusable assets (ask Mohammad for a copy, then adapt to the new project)
| Asset | From |
|---|---|
| Method and traps file (`01_Method_and_Rules.md`) | Route Optimization, Fleet |
| Automation prompt recipe (`P2_automations.md`) | Route Optimization |
| Code Builder message header (`P3_screens.md`) | Route Optimization |
| Task tracker + GitHub issues (`tasks.py`, `build_tracker.py`) | Riyadh, Fleet |
| Prototype checklist crawler (`prototype_checklist.py`) | Fleet |
| Seed and end-to-end checks (`verify_seed.py`, `e2e.py`) | Nestle, Riyadh |
| Demo-day runbook | Route Optimization |
| Handover and in-app accounts templates | Fleet |
| Credit log (`CREDIT_LOG.md`) | Nestle, Riyadh, Fleet |
| Export of live automations (`export-live.js`) | Fatoora |

Copies never carry another client's data, screenshots or accounts.
