# Lessons from UnifyApps deliveries

Each entry: what happened, the fix, the evidence. Newest project first.

## Water Company (PBIC), Nov 2026: five code apps on shared data

### Public apps and sign-in
- **Mobile app reload loop.** The app's `security` setting was never set, so the SDK used the internal `/api/workflow/execute/node` path; visitors got 401, the SDK logged out and reloaded the page every ~1.5 s, and sign-in fell into the offline fallback. Fix: set the app to `PUBLIC` with `update_code_app_settings`; calls then go to `/api-endpoint/external/...` and answer 200. Add a back-off for refused calls.
- **Offline fallback hides a broken sign-in.** Three apps treated any failed automation call (including 401/403) as "platform unreachable" and accepted the local demo PIN. Fix: 401/403 is a refusal; only network errors, timeouts and 5xx fall back.
- **Probe with the right browser.** The Chrome extension is signed in to the tenant and gives false passes. The Playwright MCP is not signed in, so it sees what a visitor sees. Read the network response body, not the screen text.
- **Lockout and logs.** Sign-in automations log node inputs by default, so test PINs end up in run history. Turn off node and variable logging; old runs still need an admin to purge.
- **Seed hashed the wrong secret.** The seed script read a Markdown table and kept the backticks around each secret, so every hash was of "`secret`" and emails were stored with backticks. Fix: strip backticks and trim table cells; lower-case emails. Check hashes offline by printing true/false only.

### Data
- **Bulk load from the main session.** 56,639 rows loaded with `tool-calls.mjs` in one pass, zero failures, after a dry run that resolved every reference. Builders cannot run the script.
- **Codes vs display.** The tenant kept product codes `IVAL-/OSKA-/ALM-`; apps showed `AQF-/AQS-/FDY-`. Apps must write the tenant form and map only on display.
- **Config that several apps read** must be changed once on the platform (for example the customer edit cut-off) or the apps disagree.

### Code apps
- One agent per app branch; five apps ran in parallel.
- The engine's translation check refuses `t()` keys built from template strings. Use fixed keys or literal maps.
- Edits flattened CRLF to LF and produced whole-file diffs. Check line endings before and after an edit; restore them in a follow-up commit if needed.
- A vendored compiled bundle can be patched, but each patch must match exactly once (keep a patch script with `--check`).
- Nobody could sign in to view new console panels, so every new piece was wrapped in an error boundary with null guards before publishing.

### Automations
- Schedule `triggerAt` must be `HH:mm:ss` (for example `07:00:00`). `07:00` saves and compiles but the deploy fails with "could not be parsed at index 5". Confirm on the first run whether the time is read as the trigger's timezone or GMT.
- Deploying a never-deployed automation starts its schedules for real. Ask first; check for duplicates (two cut-off locks existed).

### Process
- Waves of five builders (one per app) with push-only, then main-session review, publish one, probe, publish the rest: four waves of Phase 1 additions in one day.
- Agents report "done" from builds. Treat a build as compile proof only.
- A PROGRESS.md table plus a dated log after each step made every session break recoverable.

## Across all projects (Nestle Waters, Riyadh Chamber, GCL Fleet, SCA, Fatoora, Water Company)

Full notes per project: ask Mohammad.

### Data and storage
- **Update wipes.** `update_record_by_id` replaces the whole record; fields you did not send are cleared (wiped a Riyadh project). Use "update record fields by id" with SET. (Riyadh, Nestle, Fleet)
- **Fetch returns 20 rows.** A storage fetch set to ALL returns 20 rows with no error; asking Copilot for "1000" did not change the node. Use MULTIPLE with an explicit page limit (Fleet changed 26 automations). (Fleet, Nestle, Water Company)
- **Fetch output is `.objects`, not `.rows`.** Reading `.rows` returned nothing and broke settlement and metrics. (Nestle)
- **Filters.** Copilot's `additional.filter` saves but filters nothing; `searchField` is a text search, not an exact match. (Nestle, Fleet)
- **Dates.** Create date fields as the native Date type before any rows exist; text fields with a date format reject writes; seed dates as epoch ms (about 1,900 Nestle rows lost dates). `created_at`/`updated_at` are not filled for you; supplied ids are ignored. (Riyadh, Nestle)
- **No transactions or locks.** No atomic numbering, no all-or-nothing writes (254 orphan invoice lines in Fatoora). Design idempotent steps and a unique key; anything that needs a real lock (invoice counters, hash chains) may need custom code. (Fatoora)
- **Validation can pass broken writes.** Storage writes with `skipSchemaValidation: true` let wrong field names and fake object types through while the validator returned no errors. Read back every write. (Fatoora)

### Automations
- **A failed automation still returns HTTP 200**, and a `'NO'` string reads as true in the client. Return an explicit `ok` boolean and check it. (Fleet, Nestle)
- **Graph traps.** A node after an IF that also has an edge into the same Stop is dropped silently; a Stop node inside a called automation makes the caller hang. (Fleet, SCA)
- **Copilot (AI Workflows) limits.** It rejects `??`, ternaries, `.length`, `[0]`, `.map()`, `||`; it invents automation ids unless given the real ones; it writes Groovy with unset inputs, empty filters and role checks that pass every role. Read its code before deploying. (SCA, Riyadh)
- **Fast recipe.** "Copy the structure of automation X" built a new one in 15-20 minutes; small split automations beat big ones; hand fixes in the Monaco editor cost no credits (Save must be a real click). (SCA, Riyadh, Fleet)
- **Record triggers** need "Enable Webhook" on the object, and one never fired; calling the automation directly was the workaround. (SCA)
- **Draft vs deployed.** An exported definition is the draft; check `deploymentState.workflowVersion` (v3 ran while the draft was v5). Schedule `triggerAt` needs `HH:mm:ss`. (Fatoora, Water Company)
- **Logs and secrets.** `disableLogging` does not hide the input of a failed step; a PIN hash and salt showed in a run log. (Fleet, Water Company)

### Apps, Code Builder and publishing
- **Code Builder drifts.** After summarising its context it rereads the first message as the current request and undoes work (three times in SCA), or stalls until told "Write the code now". Prefix every message with the phase and the screen; one screen group per chat; at most 3 screens per prompt and 3 fix messages. (SCA, Riyadh, Nestle)
- **Code Builder cannot create automations**; build and deploy them first. It once wrote rows it was told not to and tried to create logins. It pauses at 150 steps ("continue"). Its chat broke on 15-16 Nov with "Connection ... not found"; the Headless builder agents finished the work. (SCA, Nestle, Fleet)
- **Publishing.** You cannot publish while a Code Builder turn runs; one page cannot be made public on its own; auto mode may refuse publishing, so publishing can stay with the person. (Nestle, Riyadh)
- **Public apps can expose objects.** A public app's direct object bindings may be readable by anyone with the link. Remove direct bindings to sensitive objects (staff, accounts, secrets) before making an app public; read sensitive data only through automations. (Fleet)
- **Copied pages keep foreign ids** and fail silently; changing a block's text breaks its translations. (Fatoora)
- **Arabic.** Arabic PDFs render only in Playwright mode; non-ASCII text in the Code Builder composer can drop the message. (Riyadh, Nestle)

### Identity and roles
- Users sign in with an in-app account (employee card or code plus a PIN), never a platform account. (Fleet, all)
- Recreating logins silently breaks `platform_user_id`, so every user sees the same screens; update users instead. One builder account with its role switched can prove every role. (Riyadh, Nestle)
- Do not trust identities the Code Builder agent reports (it gave the wrong user id). (Fleet)

### AI agents
- Copilot said tools were attached when none were; attach agent tools by hand and read them back. Platform-added environment and deploy tools can only be removed by an admin. (Riyadh, Nestle)

### Sessions and environments
- An open UnifyApps tab keeps showing pages after the login expired; re-check before trusting a screen. Opening several automation tabs at once froze the tenant. (Fatoora, Nestle)
- A ZATCA sandbox pass does not prove production (it skips the hash chain). (Fatoora)
- The Headless automation-agent may refuse writes on a production tenant; say which tenant the work is bound to in the brief. (Fatoora)
