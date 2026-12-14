---
name: unifyapps-automations
description: Build, debug and review UnifyApps Automations. Use when the task mentions UnifyApps, Unify Automations, or asks to design an automation with triggers (App/Callable/Schedule/Webhook), actions, logic operators (Condition, Branch, Loop, Delay, Stop, Hooks), internal nodes (Storage, Variable, Code, Utility, Analytics, Files, CSV, HTTP endpoint), or reliability settings (retry, rate limit, cache, logging). Also use when choosing between Webhook and Callable, debugging missing data pills, or planning a UnifyApps integration.
---

# UnifyApps Automations

Working knowledge of the UnifyApps automation platform, captured from the official
documentation and the Academy course. Keep this file updated as new lessons land.

## The model

Every automation is exactly **one trigger plus one or more actions**. The trigger
answers *when*, the actions answer *what happens*. Condition and Loop are actions,
not a third component.

Design any request by writing it as one sentence: "**when** X happens, **do** Y then Z".
More than one "when" means more than one automation.

## Triggers

Four official types: **App-based**, **Callable**, **Scheduled**, **Webhook-based**.

| Need | Trigger |
|---|---|
| Event from an app you have a connection to | App trigger |
| External system posts HTTP, expects nothing back | Webhook |
| Called from another automation or your code, returns a result | Callable |
| No event, just a time | Schedule |

Preference order when several work: connector, then webhook, then schedule.

**App triggers** run in two modes. *Real-time* fires on the event. *Batch* polls on an
interval because the app exposes no webhooks, and needs `polling interval`, `batch size`
and a **checkpoint limit** to avoid reprocessing. "Requires a polling interval" always
means Batch.

**Webhook**: content type (JSON / Form-URL encoded / XML), query and path parameters,
request headers, request schema, then point the source app at the URL from the Overview
section. The URL only exists **after deployment**. Always returns `204` with no body.

**Callable**: three kinds, API-based, from another automation, and interface-based.
Events: Trigger interface, Trigger via API, Trigger via automation, and the streaming
variant. API flows always end with `Respond to API request`.

**Schedule**: `Interval` (trigger every N units) or `Cron` (five fields: minutes, hours,
day of month, month, day of week). Constraints that get tested: **one schedule trigger
per automation**, **GMT only** (the Academy course; newer docs say schedules follow the
timezone, so confirm on the first real run), testable with a short interval first. On deploy,
`triggerAt` must be `HH:mm:ss`; `HH:mm` saves but the deploy fails. `Trigger in Sequence`
waits for the current run and skips triggers fired during it. Output pills: Schedule Time,
Day of Week, Month, Day of Month, **Last job time**.

### Webhook vs Callable
The difference is **direction**, not deployment or request format. A webhook is one way
and expects no response. A Callable expects a response. Need data back, use Callable.

## Actions

Two sources only: **internal connectors** (nodes named "X by UnifyApps", e.g. PII by
UnifyApps, Unify AI) and **application connectors** (Salesforce, Jira, Slack, Zendesk).

## Logic operators

- **Condition** — boolean, two paths (yes/no). Operators: equals, does not equal,
  contains, does not contain, starts with, ends with, match regex, numeric comparisons,
  **is present / is not present**. Supports AND/OR and nested groups, cloning, filters.
  At least one branch must keep a node.
- **Branch** — 3 to 11 branches, three initially. An automatic **"If no conditions are met"**
  branch catches everything else; leaving it empty makes records vanish with no error.
  The first two branches and the no-condition branch cannot be deleted. Branches can be
  copied and pasted (`paste above` / `paste below`). Engine also supports switch-style
  logic, deep trees, 40+ logical utilities, parallel execution, merging, sync points.
- **Loop** — For (list, single or batch) and While (condition). Hard limits: **100,000
  iterations per run**, **100 items per batch**, **10 second test run**. Nesting allowed.
  Continue skips an iteration, Break exits early.
- **Delay** — `Schedule Delay Until` a date/time, or `Set Delay Duration`. A delay inside
  a loop multiplies by the item count.
- **Stop** — ends **the branch**, not the automation. Parallel branches continue. Produces
  clean logs with no exception.
- **Hooks** — Pre-Hook and Post-Hook attach a child automation to an existing node without
  a call node. Target must use the **Callable via automation** trigger. Execution is
  **synchronous**, so the hook adds its duration. Optional continue-on-failure.

## Calling another automation

Parent side: Callable node, action `Call another automation`. The dropdown lists **only**
automations triggered by `Call from another automation`. `Wait for Completion` decides
whether the parent pauses for the child output (synchronous) or continues (asynchronous).
Map every input schema parameter: static, earlier output, or runtime value. Child returns
via `Return data to Automation`; API flows use `Return data to API Request`.

## Data pills and mapping

The **Input data** panel exposes Environment Variables, Run Variables, User Variables, the
trigger output, and the output of **every earlier step**. Rules:

- Any step **above** you is available, not only the previous one.
- Nothing below you.
- Inside a branch you cannot see sibling branches, only everything before the split.
- Inside a loop the current item is loop-scoped; accumulate with Variables.
- Child automation output appears only when Wait for Completion is on.
- Field names are **case sensitive**. Select from the panel rather than typing.

## Internal nodes

**Storage** — persistent CRUD. Actions: Create, Fetch, Get by IDs, Update by ID (upsert
when the id is absent), Update by Query, Delete, Count, Aggregate Metadata, Semantic Search,
Import, Export (CSV/XLS/XLSX), Share. Semantic search is natural language, never use it for
exact ids.

**Variable** — runtime only, dies with the run. Types: String, Integer, Number, Boolean,
Object, Array. Actions: Create Variables, Create List, Update Variables, Add Item(s) to List,
Find and update by name, Remove all items. Gotchas: Update requires a prior Create;
**list add actions generate no datapills**, so read from the Create node datapill; the JSON
schema describes the list **item**, not the wrapper. `Exclude field in runs` hides sensitive
values from run logs.

**Code** — Groovy, JavaScript, Python, Java, Playwright, snippets, classpath methods.
Python ships LangChain, pandas, numpy, torch, scikit-learn, transformers, spacy, nltk,
presidio, pymupdf, openpyxl, beautifulsoup4, requests, pydantic. Define SETUP SCHEMA and
RESULT SCHEMA, **return the output explicitly**, keys are case sensitive, only pre-installed
libraries exist, timeouts apply, async mode available.

**Utility** — file ops (URL to file, download as string, unzip, zip, upload base64),
conversions (HTML to text/PDF, image formats, HEIC to JPG, XML/JSON serialisation),
data processing (parse email, change encoding, filter list, **run SQL on file or on a list**,
get/set object field, template resolver), security (clean XSS, hashing, encryption),
utilities (date difference, date to epoch, sequence generator, public file URL, PDF thumbnail,
compress media, translate).

**Analytics** — Aggregate Metadata, Analytics Query (count/sum/min/max/percentage, time
ranges with previous period), Execute Analytics SQL Query, Export Reports, Convert Filter to
SQL Condition, Export SQL Query Result, SQL Update Query. SQL requires `ENTITY_` table and
`_pr_` column prefixes, plus a schema for result mapping. Works on Storage or platform data.

**CSV Reader** — fields: File, Header Row, Columns, Batch, Encoding, Delimiter, Quote
Character. Output is `Row` in single mode and `Rows` in batch. **A following step is
mandatory or the automation will not deploy.** Handles TSV and custom separators.

**Files** — Upload File from URL or Base64. Set the correct MIME type. Downstream apps
consume the file through the `fileDetails` output.

**Custom HTTP Endpoint** — Execute REST, GraphQL, REST Multipart, SOAP, Streaming REST.
Auth: Basic, OAuth 2.0, API Key, Bearer Token, Custom. Supports dynamic `{variable}` path
parameters, SSL verification, mTLS, timeouts, OpenAPI 3.0 import/export (limited for
multipart and streaming), async mode. Returns a `Result` pill with body, status code and
headers. Define **both** success and error response structures.

## Reliability

**Retry on Error** — per node. Fields: attempts, initial delay, maximum delay, backoff
factor, conditions, and final resolution (stop / continue / error path). Each attempt is a
full node execution. Retry transient failures (429, 5xx, timeouts), never 4xx. Retrying a
non-idempotent create produces duplicates.

**Rate Limit** — per node. Duration + unit, number of requests, and `Wait for Next Window`.
Proactive, unlike retry which is reactive. Without waiting you get errors or skipped work.

**Cache** — node level (TTL, **Fields to Cache On**, policy Always or On Error, Only Cache
When, evict / clear all) and API Manager policies (cache key, TTL capped at **3600 seconds**,
reusable across APIs). A missing or wrong cache key leaks one user's data to another.

**Logging** — levels Error, Warn, Info, Debug, Trace. Configure level, custom message with
data pills, `Only Log When`, field masking, `Only Log on Failure`. The **automation-level**
setting is the ceiling for node-level detail. Viewed in the run view under Logs / Input /
Output tabs.

## Formulas

Start with `=`, support `+ - * /`, node field references and 150+ functions: text
(LEN, CONCAT, UPPER, TRIM, FIND), date (NOW, TODAY, DATE, YEAR), math (ABS, ROUND, SUM,
MOD), logical (IF, AND, OR, NOT), lookup (VLOOKUP, INDEX, MATCH), statistics (COUNTIF,
SUMIF, PERCENTILE). Use them instead of a Code node for one-line work.

## Build routine

1. Write the requirement as "when X, do Y".
2. Build the trigger, run a test, inspect the real data shape.
3. Add **one** action, test again. Repeat.
4. Add the exceptional paths (NO branch, failed call, no-condition branch).
5. Save, **deploy**, activate, watch the first real runs.

Saved but not deployed means the old version keeps running. Test before activating so a bad
run does not flood production.

## Decision questions

- Two paths or more? Condition vs Branch.
- Is a response expected? Callable vs Webhook.
- Does the app push events? Real-time vs Batch.
- Does the data outlive the run? Storage vs Variables.
- Do I need the child output next? Wait for Completion on or off.
- How often is an external system called? Add rate limiting and caching.

## Recurring failure modes

- Missing `Respond to API request` on one branch leaves callers hanging.
- Testing before deploying a webhook: the URL is not live yet.
- No checkpoint on a Batch trigger: duplicate processing every cycle.
- Storing the last sync time in Variables instead of Storage: everything reprocesses.
- Reading a list from the Add Item node instead of the Create List node: empty.
- Forgetting `return` in a Code node: empty output, no clear error.
- Timezone maths on Cron: the schedule is GMT, you calculated locally.
- Empty "If no conditions are met" branch: records disappear silently.
- Retrying 4xx: wasted time. Retrying a create without protection: duplicates.

## Reference

Official docs: https://www.unifyapps.com/docs/unify-automations/
EDG study notes (45 lessons in Arabic and English with build recipes and first-time
mistakes): ask Mohammad for the "Unify Automations Study" folder.
MyDV-specific automation notes (push, deploy rights, REST fallback): `unifyapps-build-notes`.
Delivery lessons across EDG projects (fetch caps, update wipes, schedule format): `unifyapps-delivery`.
