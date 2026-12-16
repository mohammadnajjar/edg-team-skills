# EDG UnifyApps Team Skills (v2.3)

For EDG developers building **MyDV on UnifyApps**: build rules, matching Figma, testing on the phone and emulator, Nebula setup, publishing and releases. Internal to EDG.

للمطورين بفريق EDG اللي بيبنوا MyDV على UnifyApps: قواعد البناء، المطابقة مع الفيغما، التجربة عالموبايل والإيميوليتر، تركيب نيبولا، النشر والإصدارات.

## What's inside / شو فيها

| Skill | What it does |
|---|---|
| `unifyapps-working-rules` | UAT only, prod never without a direct ask, draft then publish once, saved == published, one version per build, no secrets, one Jira comment with evidence, no platform internals to the client. |
| `mydv-release-and-test` | Publish and confirm, OTA vs test APK vs store build, versionCode, where to test (/preview, phone), push through our Firebase callable. |
| `figma-parity-check` | Built page vs Figma frame: side by side, 9 checks, tab bar rules, brand tokens, phone-vs-builder causes, parity table + fix list. |
| `mydv-test-on-device` | Real-phone testing over adb, short TC format, evidence, test accounts, password error 5008, result as one Jira comment. |
| `android-emulator-testing` | Start/stop an AVD, install MyDV on it, `adb -e` when a phone is also connected, parity screenshots, emulator vs phone, the /emulator pane. |
| `nebula-setup` | Install and repair Nebula (UnifyApps Headless) on Windows, connect the project to UAT, privacy check, older-tenant workarounds. **New:** keep Nebula to UnifyApps folders and switch off its usage tracking and telemetry, in one command (`scripts/nebula-privacy.mjs`). |
| `admin-portal-ui-standards` | Admin portal UI bar (full height, no gaps, compact top bar, navy sidebar), page-by-page audit, roles, audit log. |
| `unifyapps-build-notes` | Page, data-source and automation behaviours that cost us days; Nebula tools first, REST fallback second. |
| `unifyapps-automations` | **New.** General automation design from the docs and Academy: triggers, Webhook vs Callable, logic, data pills, internal nodes, retry, rate limit, cache, logging, build routine, failure modes. |
| `unifyapps-delivery` | **New.** Running a whole delivery with Nebula: waves of builders, the publish gate, signed-out probe, public code apps, plus lessons and platform facts from every EDG UnifyApps project. |
| `golden-path-regression` | **New.** One fixed request through the entry automation after every redeploy, polled and diffed against an expected file (exit 0 pass, 1 logic regression, 2 error, 3 data blocks the run), with a precondition check and a dry-run-first reset of the rows the runs created. Generic diff: `scripts/golden_diff.mjs`. |
| `figma-to-unifyapps-build` | **New.** Figma frames built into a UnifyApps web or admin app: shared shell module, path parameters, colours in one place, the list of what no-code blocks cannot match (agree it early), and the page-by-page walk that tests frame, data, actions, language, roles and console. |
| `meeting-notes-confluence` | **New.** Meeting recap + transcript to a short Confluence meeting-note page in the DTV space (create or update, with checks). |
| `dtv-client-docs` | **New.** DTV documents like the Admin Portal Training Plan v1.1: EN + AR spec templates, the real training plan as a worked example, the EDG Word builder, one build script for Word + PDF + page previews + leak check. |

| Agent | What it does |
|---|---|
| `mydv-tester` | Runs a ticket's test cases on the phone (emulator when no phone), or /preview; evidence per TC; returns pass/fail and the Jira comment. Read-only. |
| `figma-parity-reviewer` | Compares one screen with its Figma frame (phone or emulator capture), returns the parity table and fix list. Never edits Figma or the app. |
| `release-checker` | After a publish or build: saved == published, navigation complete, version unique, versionCode up, what changed. Read-only. |
| `regression-runner` | **New.** Runs the project's golden-path regression on UAT after a redeploy and returns one verdict table with the evidence line. Resets are dry runs unless told to apply. |

| `uat-walkthrough-tester` | **New.** Walks every page of a web or admin app on UAT against its Figma frame and acceptance criteria; one table with a screenshot per page. Read-only. |

All five agents use the Nebula (`ua`) tools for reading when they are connected, and the browser otherwise.

| Mod (optional) | What it does |
|---|---|
| `android-emulator` | `/emulator` opens a pane beside the chat with the emulator screen live: Start, Back, Home, Apps, Scroll, Type, a button per on-screen element. |

## Install / تركيب

Installed with the whole EDG pack: see `README.md` at the top of `EDG_Team_Skills`.

**Needs / المتطلبات:** Android platform-tools (`adb`) and a phone with USB debugging; Python 3 with `pip install pillow markdown python-docx pymupdf` (side-by-side images, Confluence pages, DTV documents); Microsoft Word (PDF export); the Figma MCP signed in (or exported PNGs); your EDG work browser profile signed in to UnifyApps, Jira and Figma (check the signed-in account).

## Emulator pane / شاشة الإيميوليتر (optional)

1. Android Studio > Device Manager > create an AVD (recent Pixel, Google Play image).
2. Copy the helper script to its fixed place (PowerShell):
   ```powershell
   New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\edg-emulator" | Out-Null
   Copy-Item "$env:USERPROFILE\EDG_Team_Skills\edg-unifyapps\mods\android-emulator\bin\emu.ps1" "$env:USERPROFILE\.claude\edg-emulator\"
   ```
   Optional: set `EDG_EMU_AVD` to the AVD name the Start button should boot (default: the first AVD).
3. `/plugin install android-emulator@edg-skills`, restart, then type `/emulator`.
4. In the Claude desktop app the pane draws a real screenshot only in a **local** session (New session > This computer). In the terminal it is a low-resolution picture. Details: `mods\android-emulator\README.md`.

## Set up Nebula (UnifyApps Headless) / تركيب نيبولا

Nebula = the `ua` plugin (MCP tools, build agents, loops). It is not on a public marketplace: the Windows kit is **inside this pack**, `EDG_Team_Skills\kit\nebula-windows-kit.zip` (plugin 3.65.1 with the Windows fixes, the fix tool, the guide, and the privacy script).

1. `winget install OpenJS.NodeJS.LTS` and `winget install Git.Git` if missing.
2. Close every Claude window. Unzip `EDG_Team_Skills\kit\nebula-windows-kit.zip` to its own folder and run `install-on-new-laptop.cmd` (installs the plugin, applies the Windows fixes, adds `/nebula-windows` and a check at each session start, then switches Nebula off globally with its tracking off).
3. **Privacy first (required):** Nebula off globally and on only in your UnifyApps folders, with its usage tracker and telemetry off. One command, from the unzipped pack:
   ```
   node "%USERPROFILE%\.unifyapps-solutions\windows-fix\nebula-privacy.mjs" "C:\path\to\your\MyDV\folder" --block-host
   ```
   (`--block-host` asks for administrator once; `--check` only reports.) Full steps: the `nebula-setup` skill, section 7. Short version: in `%USERPROFILE%\.claude\settings.json` set `ua@unifyapps-headless` to `false` and add `env` values `NEBULA_USAGE_TRACKING=0`, `AI_CODING_TRACKER_DISABLED=1`, `NEBULA_TELEMETRY=0`; in each UnifyApps project folder add `.claude\settings.local.json` that sets the plugin back to `true` with the same `env`.
4. Open Claude in your project folder and run `/ua:setup` with `https://dtv.uat-ksa.unifyapps.com` (UAT only).
5. Sign in to UAT with your own EDG work account in the browser it opens; accept the **privacy check** (turns model improvement off on your Claude account).
6. After every `ua` update, or if tools show "Connection closed" or `/bin/bash: C:/...`: run `node "%USERPROFILE%\.unifyapps-solutions\windows-fix\nebula-fix.mjs"` and restart Claude once. Full steps and fixes: the `nebula-setup` skill ("set up Nebula").

## Example prompts / أمثلة

| عربي | English |
|---|---|
| "قارن صفحة My requests مع الفيغما" + link | "Compare the My requests screen with this Figma frame" |
| "جرّب DTVC-123 عالموبايل وجهزلي الكومنت" | "Retest DTVC-123 on the phone and give me the Jira comment" |
| "ما في موبايل، جرّب عالإيميوليتر" | "No phone here, test it on the emulator" |
| "وصّل نيبولا على هاللابتوب" | "Set up Nebula on this laptop" |
| "نشرت الموبايل، تأكد إنو كل شي تمام" | "I just published mobile, run the release check" |
| "بدي اعمل APK جديد، شو رقم الإصدار؟" | "I need a new APK, which version number is free?" |
| "التصليح مش مبين عند المختبرين" | "Testers can't see the fix on their phones" |
| "صفحة الأدمن فيها فراغ أبيض، راجع كل الصفحات" | "There's a white gap on the admin portal, audit every page" |
| "بدي اعمل أوتوميشن بيستقبل طلب ويرجع رد، كيف؟" | "Design an automation that receives a request and returns a result" |
| "بدنا نسلّم الديمو، كيف نقسم الشغل وننشر؟" | "Plan the delivery waves and the publish gate for this demo" |
| "نيبولا عم تتتبع شغلي؟ وقّفها" | "Does Nebula track my sessions? Switch it off" |
| "سجل الميتنغ على الكونفلونس" + recap | "Add this meeting to Confluence" + recap |
| "بدي مستند لـ DTV متل خطة التدريب، عربي وانجليزي" | "Write a DTV document like the training plan, in English and Arabic" |
| "طلّع نسخة 1.2 من الدليل" | "Make version 1.2 of the user guide" |
| "البلوك مبين بالبيلدر بس مش عالموبايل" | "This block shows in the builder but not on the phone" |

## Safety / الأمان
- No passwords, keys, tokens, test accounts or ids in this pack. Keep yours in a local git-ignored `test_accounts.local.json`.
- Production (`dtv.prod-ksa`) only on a direct ask from the lead.
- Nebula install links carry a token: never paste it into chat; ask for a new one if it leaks.
- Nebula's usage tracker and telemetry stay off on every laptop (`nebula-setup` section 7). Nebula loads only in UnifyApps project folders.
- Atlassian API tokens: set `CF_USER` / `CF_TOKEN` in your own terminal; revoke any token that was pasted into chat.
- `unifyapps-delivery` lessons name past EDG clients. Internal only: never share this pack or quote those lessons to a client.
