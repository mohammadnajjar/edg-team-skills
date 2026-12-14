# UnifyApps working rules: reasons and examples

## 1. UAT only
- UAT host: `https://dtv.uat-ksa.unifyapps.com`. Web and admin test links: `https://dtv.uat-ksa.unifyapps.com/p/0/interfaces/<app>/preview/<page>`.
- Production host: `https://dtv.prod-ksa.unifyapps.com`. It belongs to the lead. No reads that change state, no saves, no publishes, no automation deploys there without a written ask for that exact action.
- Production work (for example the push route) is a copy of what was proven on UAT, done on request.

## 2-3. Draft, publish, saved == published
- **Why:** one publish once shipped 22 draft saves by another developer along with the intended fix; another time a later publish landed on top of a fix and testers saw the old screen.
- After publishing: versions list, check the number and the time, and that no one else published after you.
- Guests see only the published version. A "public page" check as a guest shows nothing until you publish.
- Navigation check before publish: open the draft navigation and the deployed one side by side. Missing items: copy them back, reload the builder, then publish. A menu item added by API shows only after it is opened and saved once in Settings > Navigation.

## 4. Shared draft
- Several developers edit the same app draft. Theme, welcome pages, Home and navigation are the usual collisions. Message the person before you change or publish them.

## 5. One version per build
- **Why:** one version number was once used by four builds (store, Huawei, two cancelled tests). Testers and stores could not tell them apart.
- Name builds internally `<version> - V<interface version>`; tell testers only the version.
- Check the store versionCode goes up too. If it stays the same across builds, stores reject the upload: raise it with the platform vendor before uploading.
- Build service failures ("Unknown error", "could not be dispatched") still use up the number.

## 6. Secrets
- Never in: page code, automation code (including log statements and debug response fields), chat, commit messages, Jira, screenshot captions, memory notes.
- Automation run logging: switch off logging of password and code fields. If you add a temporary `reason` field to a response to debug, remove it after.
- Before sharing a folder or zip: grep for `password|token|PRIVATE KEY|@gmail`.

## 7-9. Jira
- One comment per reply round, edited when more news comes. Answer only what QA raised: no build numbers, no extra context.
- Jira editor focus: typing while the editor is not focused fires shortcuts (for example "i" changes the assignee). Click "Add a comment", take a screenshot, focus the editor, type one letter and check it landed, then type the rest. After a page shift, a click can open Edit on an older comment: check before typing.
- Evidence: attach the phone screenshot or the `/preview` screenshot per fixed item. For a flow (sign-in, apply, push) attach a short recording.
- Status: move only when every acceptance criterion is met. On DTV, "QA" = Testing done; the tester moves it back to In Progress on a fail.

Comment shape (English, short):
```
Fixed and published on UAT. Please update the app and retest.
1. <item QA raised>: <what it does now>. [screenshot]
2. <item QA raised>: <what it does now>. [screenshot]
Not changed: <item>, <one-line reason>.
```

## 10. Platform internals
| Never write to the client | Write instead |
|---|---|
| Block, page, automation, data-source, user ids | The screen name and behaviour |
| V150, build 67, interface version | "the latest update" |
| Platform error codes (5008, 401, 500) | What the user sees and what changed |
| Vendor bugs, "UnifyApps does not support" | "This is being handled with the platform team" only if the lead agreed the wording |

## 11. Decide yourself
- The lead wants finished, professional results, not a stream of "A or B?" questions.
- Prefer hide over delete, draft over publish, copy then edit over overwrite.

## 12. Browser
- Browser automation must run in your EDG work browser profile. If it connects to a personal profile, stop and ask.
- Do not test app sign-in in a `/preview` tab in the same browser session as the builder: a sign-in attempt there ends the builder session. Use a separate profile or the phone.
