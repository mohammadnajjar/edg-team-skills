# Platform facts (checked in real work)

| Area | Fact | Source |
|---|---|---|
| Code app security | Public apps need `security: PUBLIC`; otherwise calls use `/api/...` and visitors get 401 | Water Company mobile, 18 Nov 2026 |
| Callable endpoint | Public calls: `POST https://<app>-<env>.tensor-prod.unifyapps.com/api-endpoint/external/workflow/execute/node`; result in `data.response` | live network reads |
| Calling an automation from a code app | data source on `callables_call_automation` (`automationId`, `synchronous: true`, `parameters`), run with `useExecuteWorkflowNodeMutation` | Water Company wiring |
| Schedule trigger | `triggerAt` must be `HH:mm:ss`; `HH:mm` fails at deploy | deploy error, 18 Nov 2026 |
| Storage fetch | "Fetch ALL" returns 20 rows unless paged | Fleet, Nestle |
| Dates | Seed dates as epoch ms into date/number fields | Nestle R2 |
| Translation gate | Code Builder refuses `t()` keys made from template strings | Control Tower, driver |
| Branch hold | One push at a time per code app branch | Code Builder |
| Folder binding | `solution open --override-folder` accepts a folder with `.git` | `workspace-layout.mjs` |
| Builders and scripts | Builders may not run `tool-calls.mjs`; bulk work runs in the main session | `tool-guard.mjs` |
| Parallel builders | At most 6 at once (`AGENTS_AT_ONCE`) | `batches.mjs` |
| Privacy check | Expires daily, per host; rerun `privacy.mjs` then `privacy-browser.mjs check` | session |
| Automation logging | Node and variable logging on by default; turn off for automations that take secrets | sign-in automations |
