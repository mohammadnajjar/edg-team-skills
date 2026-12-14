---
name: unifyapps-working-rules
description: "Build rules every EDG developer follows when working on the MyDV app and admin portal on UnifyApps. This skill should be used at the start of any UnifyApps build, fix, publish, store build or Jira reply on MyDV: UAT only, production never without a direct ask, draft vs publish and the saved-equals-published check, one version number per build, no secrets in code, chat or tickets, one Jira comment per reply round with screenshot or video evidence, and no platform internals in replies the client can see. Triggers include: قواعد الشغل على يونيفاي, قبل ما انشر, قبل ما رد عالجيرا, شو القواعد, working rules, before I publish, before I reply on Jira, can I touch prod, UnifyApps rules."
---

# UnifyApps working rules (MyDV)

Apply these rules to every UnifyApps task on MyDV. Each one comes from a real incident. Reasons and examples: `references/rules-detail.md`.

## The rules

1. **UAT only.** Build, fix and test on `https://dtv.uat-ksa.unifyapps.com`. Production (`https://dtv.prod-ksa.unifyapps.com`) is never touched (no saves, publishes, deploys or test runs) without a direct ask from the lead for that exact action. Moving work to prod goes through a changeset with approval.
2. **Draft first, publish once.** Save to draft, test on Preview or the phone, batch the fixes, then publish once with a short note. Publishing affects every tester. Publishing mobile or admin needs the lead's go unless it is part of an agreed fix round.
3. **Saved == published.** After every publish, open the versions list. The new published version must be the latest saved version and carry your time. If someone published after you, re-check your pages. Before publishing, compare the draft navigation (side menu, tab bar) with the deployed one; items have silently dropped out of the draft twice.
4. **Someone else may be in the same draft.** Check who saved last before touching shared pages (theme, welcome, home, navigation). Tell them before you publish their work with yours.
5. **One version per build.** Every APK, AAB, Play, Huawei or any other build gets a new version number. Read the Releases list and take the next number above the highest ever used; failed and cancelled builds count. Overwrite the pre-filled number. Click Build or Send once.
6. **No secrets anywhere.** No passwords, OTP codes, API keys, service-account JSON or private keys in page code, automation code, chat, commits, screenshots or Jira. Test accounts live in your local git-ignored `test_accounts.local.json`. A key pasted into chat is burnt: tell the owner to rotate it. Keys are pasted into the connection form by their owner, not by Claude.
7. **One Jira comment per reply round.** Finish every test first, then post one comment. More news in the same round: edit that comment, never add a second. Reply only to what the QA comment raised. Do not post when the lead already replied; ask first.
8. **Evidence for every fix.** Attach a screenshot (or a short screen recording for flows) to the Jira comment for each fixed item: from the real phone for mobile, from the `/preview` link for web and admin.
9. **Move a ticket only when every acceptance criterion passes.** Otherwise comment and leave the status. On the DTV board the "QA" column is the status "Testing done".
10. **No platform internals in client-visible replies.** No block, page, automation or data-source ids, interface versions (V150), build codes, platform error codes or vendor issues. Describe the behaviour: "Fixed and published on UAT. Please update the app and retest."
11. **Decide yourself, prefer reversible.** Naming, layout polish and test-data cleanup: choose the most professional option and report it in one line. Hide or draft rather than delete. Ask only for platform CONFIRM dialogs, real deletes, publishing, prod and anything sent to the client, batched into one question.
12. **Work browser profile.** Use your EDG work browser profile and check the signed-in account (top right) on UnifyApps, Jira and Figma before reading or writing.

## How to use

- Read the rules at the start of the task. Open `references/rules-detail.md` when one needs interpretation.
- When two rules pull apart, the stricter one wins: "ask" beats "act" for publish, prod and client replies.
- Related skills in this pack: `mydv-release-and-test` (publish and builds), `mydv-test-on-device` (phone tests), `figma-parity-check` (match the design), `unifyapps-build-notes` (platform behaviours).
