---
name: unifyapps-build-notes
description: "Platform behaviours learned building MyDV pages and automations on UnifyApps, so they are not rediscovered: page bindings and visibility, data sources that do not run, executeScript limits, iframe messages, themes on native, auth and sign-out, password policy, automation logging, deploy rights, dead HTTP calls, push through our Firebase callable, and saving or deploying through the REST API when the builder tools are not available. This skill should be used when building or debugging a MyDV page or automation on UnifyApps, especially when something works in the builder but not on the phone, or an automation run fails or cannot be read. Triggers include: البلوك مش ظاهر, الداتا سورس ما اشتغل, الأوتوميشن فشل, ما بقدر اقرا الرن, شغال بالبيلدر مش عالموبايل, page not loading data, visibility not working, automation failed, cannot read the run, deploy automation, UnifyApps gotcha."
---

# UnifyApps build notes (MyDV)

Look up the symptom before debugging from scratch. Phone-vs-builder visual causes are in the `figma-parity-check` skill (`references/native-parity-causes.md`); this skill covers logic, data, auth and automations.

- Pages, data sources, bindings, scripts: `references/pages-and-data.md`
- Automations, push, deploy, REST fallback: `references/automations.md`

## The ten that cost the most time
1. A `{{ }}` text only evaluates when the block declares what it depends on; and an old translation key in the page's i18n namespace overrides new text. Delete the key when changing text by API.
2. Visibility comparing with text "true"/"false"/"0" fails on the phone. Use one flat `{{ cond ? 'show' : 'hide' }}` equals `show`.
3. An automatic data source runs only if a visible block references it directly. Data-source callbacks do not fire on automatic, periodic or script-triggered runs: put onSuccess actions on the `controlDataSource` action instead.
4. Periodic data-source intervals are in **milliseconds** (20 means 20 ms: a request storm).
5. Iframe `onMessageReceived` messages can arrive as a JSON **string**: parse before checking `.type`.
6. Global-page onPageLoad and `setTheme` do not run on native.
7. Sign-out must be a full logout, not a soft logout, or the session survives.
8. The platform refuses word-like passwords (5008) even when they meet the listed rules.
9. Automation run logging off means runs cannot be read: turn it on (without sensitive fields) while debugging.
10. A dead HTTP call inside an automation marks every run "completed with failure": remove it.

When a fix needs a platform change you cannot make (for example a store build setting or a missing action type), write it down for the lead to raise with the vendor; do not work around it in a way that hides the gap from testers.

## Tools: Nebula first, REST second
- When UnifyApps Headless (Nebula, the `ua` plugin) is connected (setup: `nebula-setup`), build and read through its tools and agents: page and block config, automation code, objects, read-back after every save. It saves drafts; publishing stays a person's decision.
- Its loops (native design critic, native run-test, native fix, app verify) cover much of the parity and test work in this pack; this pack still works without them.
- Not connected or a tool missing on this tenant: use the builder, or the REST fallback in `references/automations.md`.
