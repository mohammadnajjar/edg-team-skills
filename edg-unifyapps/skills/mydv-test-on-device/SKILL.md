---
name: mydv-test-on-device
description: "Test MyDV fixes on a real Android phone over adb (and web or admin pages on the /preview link), with short test cases and screenshot or video evidence posted as one Jira comment. Covers installing the APK (with a push-and-pm-install fallback), fixing an offline adb device, restarting the app after publish, screencap and screenrecord, reading the screen with uiautomator, typing safely, local test accounts, new-account sign-up, the platform weak-password error 5008, and email codes that are never printed. This skill should be used whenever a MyDV ticket or fix must be tested, retested or proven on a device. Triggers include: جرّب عالموبايل, جرب التيكت, اختبر التصليح, صوّر الشاشة من الموبايل, الموبايل مش ظاهر بـ adb, test on the phone, retest this ticket, run the test cases, adb device offline, screenshot from the phone, record the flow."
---

# Test MyDV on the device

Rules: `unifyapps-working-rules` (UAT only, no secrets, one Jira comment with evidence). Getting the fix onto the phone: `mydv-release-and-test`.

## 1. Plan the test cases
Write one TC per acceptance criterion or QA point, short:
```
TC-<ticket>-<n> | <title>
Steps: 1. ... 2. ... 3. ...
Expected: <what the user should see>
Actual: <what happened>
Evidence: <file name>
Status: Pass / Fail / Blocked (<reason>)
```
Cover the states the ticket touches: guest and signed in, empty and filled, error (wrong input, no network) if relevant.

## 2. Prepare the phone
1. `adb devices` shows the phone as `device`. Offline or unauthorized: `references/adb-commands.md`. No phone at hand: iterate on the emulator (`android-emulator-testing`, `adb -e`), then do the final check on the phone. Phone and emulator both connected: pass `-d` (phone) or `-e` (emulator) on every command.
2. Install the build the testers have, or confirm its version (`dumpsys package`). Clean install (uninstall first) when testing first launch, sign-up or push registration.
3. After any publish or OTA: force-stop and open from the launcher. Never open through a `matrix://open?url=` link: it signs the user out.

## 3. Run
- Use test accounts from your local, git-ignored `test_accounts.local.json`. Never write their emails or passwords into Jira, chat or files that are shared.
- Email codes: read them in the test mailbox and type them; never paste a code into chat or a ticket.
- New account path: a fresh email alias, sign up, code, password, interests, Home. Password rules: `references/accounts-and-passwords.md` (the platform refuses word-like passwords with error 5008).
- Screenshot every step that proves the expected result: `adb shell screencap -p /sdcard/s.png; adb pull /sdcard/s.png TC-<ticket>-<n>_<step>.png; adb shell rm /sdcard/s.png` (in PowerShell 5.1, `adb exec-out screencap -p > x.png` corrupts the PNG; that form is fine in Git Bash or macOS). For a flow, record: `adb shell screenrecord --time-limit 60 /sdcard/tc.mp4` then pull it.
- Blank or wrong region: dump the screen (`uiautomator dump`) and read element bounds before guessing.
- Web and admin: test on the `/preview/<page>` link only, screenshot there. Sign-in does not run in preview.

## 4. Report
- One Jira comment per ticket per round (edit it if more comes). English, short, evidence attached:
```
Retested on Android (<model>), latest UAT update.
TC-1 <title>: Pass. [TC-1.png]
TC-2 <title>: Fail. Expected <x>, got <y>. [TC-2.png]
```
- No ids, interface versions, account emails or codes in the comment.
- Move the ticket only if every acceptance criterion passed.

What only a real phone proves: push delivery and registration, biometrics, camera and QR, 3D map, deep links from other apps, notification permission prompt, offline behaviour, store-build behaviour.
