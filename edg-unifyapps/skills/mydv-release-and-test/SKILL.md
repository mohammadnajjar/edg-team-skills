---
name: mydv-release-and-test
description: "Publish and release flow for the MyDV mobile app and admin portal on UnifyApps: publish and confirm saved equals published, how a fix reaches a phone (OTA update vs test APK vs store build), unique version numbers and versionCode, what Preview shows versus what guests and testers see, where to test web and admin (the /preview link), and push through our own Firebase callable. This skill should be used before and after any publish, OTA, APK or store build, and when a tester says a fix does not show on their phone or push does not arrive. Triggers include: انشر, اعمل بيلد, نزّل APK, ابعت OTA, التصليح مش مبين عند المختبرين, الإشعارات ما وصلت, publish MyDV, build an APK, store release, OTA update, fix not showing on the phone, push not arriving."
---

# MyDV: publish, release, reach the phone

Rules first: `unifyapps-working-rules` (UAT only, one version per build, saved == published). Phone test method: `mydv-test-on-device`.

## 1. Before publishing
1. Check who saved last on the pages you touched; coordinate with them.
2. Compare the draft navigation (side menu, tab bar) with the deployed navigation. Copy back any missing items, reload the builder.
3. Batch the fixes. Get the lead's go unless this is an agreed fix round.

## 2. Publish and confirm
1. Publish from the builder with a short note ("UAT round 2 fixes").
2. Versions list: new published version = latest saved version, with your time. Someone published after you: re-check your pages.
3. Guests see only published pages. Re-run any guest check after publishing.

## 3. How a fix reaches a phone
| Phone has | Gets the fix by |
|---|---|
| Store build (Play internal or production, Huawei) | Releases > "Push an OTA update", or a new store build. Native builds bundle the pages of the interface version they were built from. |
| Test APK | OTA, or a new test APK. |
| UnifyApps Preview app | Runs the saved **draft**. Good for your own checks, never proof for testers. |

After any publish or OTA: **force-stop the app and open it again** from the launcher, or the phone keeps the old version. After a theme change, exit fully and reopen; the phone caches themes.

## 4. Builds and versions
- New version number for every build on every channel (see the working rules). Overwrite the pre-filled number. Click once.
- versionCode must also go up; stores reject a repeat. If it is stuck, raise it with the vendor before uploading.
- Store fixes (icon, splash, labels, privacy text): change in Settings > Brand Assets / Splash Screen or the pages, publish, new build, upload. Check the store reviewer account is active (it locks after repeated failed sign-ins) before submitting.
- Vendor build failures still consume the number; take the next.

## 5. Where to test
- **Web and admin portal:** only the builder's `/preview/<page>` link (`https://dtv.uat-ksa.unifyapps.com/p/0/interfaces/<app>/preview/<page>`), never the published app link. Sign-in does not run in preview: signed-in checks are on the phone, or in the builder's Interactive Canvas (clicks there are real actions as the builder user).
- **Mobile:** a real Android phone over adb is the proof (`mydv-test-on-device`). The emulator is fine for layout only; push, biometrics, camera, 3D map and store-build behaviour need the phone.
- Evidence per fixed item goes on the Jira ticket (working rules 7-8).

## 6. Push notifications (decided route)
- Push goes through **our own Firebase callable automation** ("MyDV - Send push via Firebase"), called from the announcement and the DRL, Venture and Leasing status automations. Do not rely on the platform's built-in Send Push step; it does not deliver on UAT.
- A phone receives push only after the user **opens the current build, signs in and visits Profile or My Requests once** (that registers the device). Tell testers on old installs to update and do this.
- Test builds register under the app's preview id, store builds under the main id. Test both when it matters.
- iOS needs the Apple push key (pending the Apple account). Production needs its own Firebase connection and the same automation changes: only on a direct ask.
- The Firebase service-account key is pasted by its owner into the connection form. Never into chat or files.

Release-day checklist: `references/release-checklist.md`.
