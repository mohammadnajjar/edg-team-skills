# Automations

For general automation design (triggers, nodes, pills, reliability), use the `unifyapps-automations` skill in this pack. This file is MyDV-specific.

## Debugging runs
- Run logging off = runs cannot be read. Turn logging on while debugging, with password, code and token fields excluded; turn it back to the agreed setting after.
- To see why a step failed without logs, a temporary `reason` field in the response works; remove it before the next deploy.
- A dead HTTP call (404 on a removed file or endpoint) marks every run "completed with failure" even when the useful part worked: remove the call.
- Validation refuses to save a node that uses an inactive connection: keep that branch in draft until the connection is active.

## Deploy
- Saving is not deploying. After save, deploy the new version and read back the deployed version number.
- Some automations need a person with deploy rights to press Deploy; if your deploy is refused by a permission check, ask that person.
- UAT only. Production deploys are on a direct ask.

## Calling other automations
- Side jobs (audit log, push) are called asynchronously with "continue on error", so a failure never blocks the user's action.
- Callable automations take typed inputs; Groovy code-node inputs are objects, not JSON strings.

## Push (decided route)
- Our callable "MyDV - Send push via Firebase" sends through the Firebase connection. The announcement and the DRL, Venture and Leasing status automations call it.
- Receivers are an **array** of user ids.
- The platform's own Send Push step is not used (it does not deliver on UAT).
- Devices register when the user opens Profile or My Requests on the current build. Test builds register under the app's preview id, store builds under the main id.
- The Firebase key is entered in the connection form by its owner. Never in code, chat or files.

## Password and account automations
- Set Password and Create User must apply the platform's real rules before calling the platform (see the weak-password note in `mydv-test-on-device`), and on failure must restore the verified state so the user can retry without a new code.
- Turn off logging of password and code fields on these automations.

## REST fallback (when builder tools are not loaded)
Use the signed-in builder session in your work browser; never paste session tokens into chat or files.
- Deploy an automation: `POST /api/workflow-definition/<id>/deploy?version=<draft version>`.
- Save an automation with validation feedback: `POST /api/workflow-definition/saveAndReturnViolations`.
- Read a page: `GET /api/entity/e_component/<pageId>`; list an app's pages: `GET /api/entity/e_interface/<appId>`; read a page data source: `GET /api/entity/e_data_source/<id>`.
- Save a page: `POST /api/entity/create-update-or-delete/hierarchical` with the full page entity, `requestType: 'UPDATED'`, the app as parent and the page's i18n namespace in `preUpdateEntities`. New page data source: same endpoint, `requestType: 'CREATED'`.
- Deployed (published) navigation for comparison: `GET /api/entity/deployed/e_interface/<appId>`.
- Read back after every write. Prefer the builder for anything you cannot read back.

## Objects, background jobs and parallel builds (any UnifyApps project)
Learned on a multi-automation recommendation engine on UAT; they apply to any project.
- **Values outside a number field's minimum or maximum are dropped silently** (HTTP 200, zero rows saved). Keep values in range, or read the row back after the write.
- **A unique index can exist that `describe` does not show.** A second run with the same id then fails with E11000. Give every call its own id (a run token or a timestamp), and for a retried step check what already exists before you write again.
- **`uniqueKey: true` on a field is enforced**, also under a true parallel race (E11000, HTTP 500 on the duplicate). Deleting the row frees the key.
- **Background jobs:** start them through an asynchronous call to another automation (`synchronous: false`). An object can report that it does not support webhooks, so there is no "record created" trigger: use the async call, or a schedule.
- **Rule values and held slots can live in a different object than their names suggest** (for example a `*_rule_value` object next to `*_rule`). Read the automation's own code for the object it reads before you seed data.
- **Parallel builders can flatten a page tree.** Two builders saving the same app at once rewrote nested page paths (for example `/requests/:id/building`) into flat ones. A page that reads path parameters breaks. After any parallel app build, read the page paths back and compare with the list you expect; restore with the page-path update tool.
- **Objects owned by another user may refuse your edits** (error 5011 with no EDIT right). Save the field additions you need as a file in the work folder and ask the owner or an admin to apply them, or to give edit rights; meanwhile build on objects you own.
- **Agents need a model at creation.** If the approved model is not connected yet, create the agent unpublished on a placeholder, write down what must change before use (model, content filter, PII masking, publish, the id set in the automation's setting), and keep the automation's agent step behind an empty setting so it returns a pending result instead of failing.
- **Sharing:** the tools share role-wide only (a member role with Edit reaches every object and workflow on the tenant). Write the list of what to share for the tenant admin instead.
- A golden-path run after every redeploy catches what these hide: see `golden-path-regression`.
