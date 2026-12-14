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
