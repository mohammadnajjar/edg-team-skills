# Building a golden-path runner and reset for a new project

The diff is generic (`scripts/golden_diff.mjs`). The runner and the reset are small, project-specific scripts. Write them from this pattern; do not copy ids from another project.

## Calling the platform from a script

Run from the bound project folder, in the main session or a person's shell, so the script uses the same sign-in, tenant and delete gate as the UnifyApps Headless tools. The plugin ships a tool caller (`scripts/tool-calls.mjs` in the plugin folder, the path changes with the plugin version: read it from an environment variable such as `UA_TOOL_CALLS`, never hard-code it in two places).

```js
const { openTools } = await import(pathToFileURL(TOOL_CALLS).href);
const obj  = openTools('object');           // get_records, apply_record_edits
const auto = openTools('automation-code');  // trigger_workflow_run
```

The caller may return the MCP envelope or the parsed value. Unwrap both: `content[0].text` as JSON, else `structuredContent`; throw on `isError` and on `success === false`.

Builders may not run `tool-calls.mjs`; the main session or the person does.

## Runner skeleton

```
precondition()        -> reads live data; prints INFO / WARN / BLOCK lines; exit 3 on BLOCK
if --check: exit 0 after a passing precondition
token   = prefix + Date.now()
run     = trigger_workflow_run(entryId, runType: 'workflow_test', triggerInput: {...request, token})
requestId = run.output.request_id            // refuse and exit 2 if the entry said ok:false
poll    = get_records(requestObject, request_id = requestId) every 3 s until ready|failed, cap 120 s
records = get_records(resultObject, exact ids from the request)    // never "latest"
write runs/<requestId>.json  { request, options, rejects, ... }
exit golden_diff(run file, expected)  // 0 pass, 1 fail
catch -> print ERROR, exit 2
```

## Precondition ideas

- Rows that the rules count in the golden window (`status IN (...)` on the golden items), both UTC months when the window crosses a month edge.
- Held or reserved slots in the window.
- The active rule or price version equals the one in the expected file (INFO line, not a block).
- Anything that is `in_approval` on the golden items (WARN: approving it breaks the next run).

## Reset skeleton

```
runs = get_records(requestObject, token STARTS_WITH prefix)  minus --keep, refuse if the baseline id matched
for each run id:
  for (object, filter) in children-first plan:
    n = count(object, filter); print counts
    if --apply and n > 0:
      dry = apply_record_edits(object, dryRun: true, edits:[{op:'delete', filters}])
      apply_record_edits(object, edits:[{op:'delete', filters, expectedCount: dry.matched}])
      // CONFIRM_REQUIRED (d_...) -> ask the person, then repeat the same call
```

Write the plan (which object, which filter, how many rows today) in a `reset_plan.md` next to the scripts, with a section for data that makes the golden run fail and is **checked, not changed**.

## Evidence

- `runs/<id>.json` for every run you quote.
- A paste-ready issue comment per change: request, expected outcome, command, result, run id.
