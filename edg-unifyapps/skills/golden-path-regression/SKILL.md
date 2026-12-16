---
name: golden-path-regression
description: "Prove that a chain of UnifyApps automations still gives the same answer after every change. One fixed 'golden' request goes through the entry automation with a fresh test token, is polled until it finishes, and its output is diffed against an expected file (names, ranks, rule keys exact; computed numbers within a tolerance). A precondition check stops the run when test data in the window would fail it for a non-logic reason, and a dry-run-first reset removes only the rows the runs created. Use after redeploying any automation in a chain, before a UAT sign-off, when a client asks 'does it still work', or when the same scenario is being retested by hand. Triggers: golden path, hero run, hero request, regression run, smoke run after deploy, شغل الاختبار الذهبي, تأكد انو ما انكسر شي بعد الديبلوي, ريقريشن, تصفير بيانات الاختبار."
---

# Golden-path regression for an automation chain

Hand-testing one automation after a redeploy proves that one automation. The break is usually in the next one down the chain. A golden run sends the same request through the **entry** automation every time and compares the final records with a saved answer. One command, one verdict, one line of evidence.

It was built on a recommendation engine (request, model call, rule checks, ranking, approval) and has caught regressions after redeploys of three different automations. The pattern fits any chain that ends in records: pricing, approvals, scoring, matching.

## When to use it

- After you redeploy **any** automation that the entry automation calls, directly or through a background job.
- Before UAT starts and before a sign-off paper is written.
- When someone asks "is it still the same as last week".

Not for UI checks (use `mydv-tester` or the signed-out probe in `unifyapps-delivery`) and not for load tests.

## The five parts

Keep them in one folder in the project repo, for example `tools/golden/`.

| Part | What it is | Rule |
|---|---|---|
| `golden_request.json` | The one fixed request: the inputs of the entry automation, plus a `token_prefix` such as `TEST-GOLDEN-`. | Model it on a real case the client knows. Dates far enough ahead that real data never lands in the window. |
| `golden_expected.json` | The saved answer as a list of checks (see `scripts/golden_diff.mjs`). | Exact for names, ranks, ids and rule keys. A tolerance only for computed numbers, and say why. |
| Precondition check | Reads the live data the chain depends on and stops with exit 3 when it would make the run fail. | A data problem must never look like a logic regression. |
| Runner | Submit, poll, read the records by exact ids, write the run file, diff. | Exit codes below. |
| Reset | Removes the rows runs created, by token prefix only. | Dry run by default. See "Reset". |

## Exit codes (same for every project)

| Code | Meaning | What to do |
|---|---|---|
| 0 | PASS | Log the run id after the deploy. |
| 1 | FAIL: logic regression | Read the failed checks; the change you just deployed is the first suspect. |
| 2 | Error or timeout | Tool failure, an entry refusal, or no finish in the poll limit. Not a verdict. |
| 3 | PRECONDITION FAIL | Test data in the window blocks the chain. Fix the data, not the code. |

## Steps

1. **Make sure the chain is deployed.** The entry automation starts the **deployed** version of the next one. A saved draft does not run. Deploy first, read back the deployed version number.
2. **Precondition (`--check` only).** Examples of what it reads: offers or bookings in the golden window that the rules count, held slots, the active rule version against the expected one. Month and day limits are usually **UTC**: a window that starts at local midnight can sit in the previous UTC month, so check both months.
3. **Submit** through the entry automation as a test run with a **fresh** token every time (`<prefix><epoch ms>`). Reusing an id fails on unique indexes that `describe` does not show, or returns the old result.
4. **Poll** the request record every few seconds until `ready` or `failed`, with a cap (120 s worked for a model call). A timeout is exit 2.
5. **Read the result records by exact ids**, not by "latest". Write them to `runs/<request id>.json` so the evidence is in git.
6. **Diff** with `scripts/golden_diff.mjs <run file> golden_expected.json`. Paths, `equals`, `approx` + `tolerance`, `length`, `sameSet`, `empty`. Example files are in `references/example/`.
7. **Record** one line: `Golden run <id> after <automation> v<n>: PASS`. Put the same line in the issue or Jira comment of the change. A failed run goes in too, with the failed checks.

How to build the runner and the reset for a new project: `references/runner-pattern.md`.

## Reset (clean up test rows)

- **Scope by token prefix only.** Find the runs from `idempotency_token STARTS_WITH '<prefix>'`, then delete the rows each run created by its own request id, children first and the request row last, so a half-finished reset can be resumed.
- **Dry run is the default.** It prints counts per object and filter and writes nothing. `--apply` deletes. `--keep <id>` leaves the run you quote as evidence.
- **Every delete waits for the person's yes.** The platform answers `CONFIRM_REQUIRED (d_...)`; ask, then repeat the same call. Never find a way around the gate.
- **Never touch** the baseline run the expected file came from, seed data the golden request needs (channels, rule values, cost rows), or other test data. Report those separately.
- Read back: the second dry run must show only the kept runs and the baseline.

## Pitfalls we hit

- An approval or booking left `in_approval` on the golden items can break the next run the moment someone approves it. The precondition check should **warn** about those, not only block on the final statuses.
- A background job started with `synchronous: false` can finish after the entry returns: poll the record, never trust the entry's response alone.
- A number outside a field's minimum or maximum is dropped silently (HTTP 200, no row). If a golden record is missing, check ranges first.
- The golden window ages: dates in the past change what a rule counts. Move the window forward on purpose and record the new baseline in the expected file's commit message.
- Tolerances hide real drift. Keep them small and name the reason next to the check.

## Rules

- UAT only. Never a production tenant.
- Test data only; never a real customer's record as the golden request.
- No tokens, keys or logins in the folder, the run files or the evidence line.
- The runner writes only through the entry automation. Anything else it does is a read.

## Related

`unifyapps-delivery` (hero story, reset chain in `references/method.md`), `unifyapps-automations` (design and reliability), agent `regression-runner` (runs this skill and returns one table).
