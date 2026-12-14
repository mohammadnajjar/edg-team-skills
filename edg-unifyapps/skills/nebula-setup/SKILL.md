---
name: nebula-setup
description: "Set up and repair Nebula (UnifyApps Headless, the ua plugin) on a Windows laptop for MyDV work: install it from the EDG Windows kit, run the Windows fix tool, connect the project folder to the DTV UAT tenant with /ua:setup, pass the privacy check, work around tools an older tenant lacks, and keep the plugin to UnifyApps folders with its usage tracker and telemetry switched off. This skill should be used on a new laptop, after a ua plugin update, when Nebula reminders show up in unrelated work, when someone asks whether Nebula tracks their sessions, or when ua tools fail on Windows with errors such as Connection closed, /bin/bash: C:/... No such file or directory, 'C:\\Program' is not recognized, privacy check account-not-read, flashing git.exe windows, or does not have the get_app_entities tool yet. Triggers include: وصل نيبولا, شغل نيبولا, نزّل نيبولا, اربط المشروع بنيبولا, نيبولا عم تتتبع شغلي, وقف تتبع نيبولا, set up Nebula, stop Nebula tracking, install UnifyApps Headless, connect Nebula, ua tools not working."
---

# Nebula (UnifyApps Headless) on Windows

Nebula is the former name of the UnifyApps Headless plugin (`ua`): MCP tools, skills, build agents and loops that read and change the tenant directly. The vendor's installer is a Linux script and the plugin ships with Windows bugs, so EDG installs it from a Windows kit and repairs it with one fix tool. Do not debug those bugs by hand.

Rules still apply (`unifyapps-working-rules`): UAT only, never production without a direct ask, never publish without the lead's go.

## 1. Install (new laptop)
1. Take `kit\nebula-windows-kit.zip` from the EDG pack folder (`EDG_Team_Skills\kit`) (plugin 3.65.1 with the Windows fixes; it is not on a public marketplace). Unzip it to its own folder.
2. Install what is missing: `winget install OpenJS.NodeJS.LTS`, `winget install Git.Git`.
3. Close Claude Desktop and every Claude window.
4. Run `install-on-new-laptop.cmd` from the unzipped kit. It installs the plugin, applies the fixes, adds a `/nebula-windows` command and a hook that re-checks the plugin at each session start, copies `nebula-privacy.mjs` to `%USERPROFILE%\.unifyapps-solutions\windows-fix\` and runs it (plugin off globally, tracking off).
5. Turn Nebula on for your project folder (section 7): `node "%USERPROFILE%\.unifyapps-solutions\windows-fix\nebula-privacy.mjs" "<project folder>" --block-host`.
6. Open Claude on your project folder.

## 2. Fix the machine (any time, and after every ua update)
```bash
node "$HOME/.unifyapps-solutions/windows-fix/nebula-fix.mjs"
```
- `Done. RESTART Claude`: restart Claude once (MCP config is read only at session start), then continue.
- `Everything is fine`: continue.
- `PROBLEM`: it names what to install or what changed; fix that and run again.
- `No plugin found`: install from the kit (step 1).
- `changed shape`: a new plugin version changed that file; the vendor may have fixed the bug. Test before forcing a patch.
- `NO TOOLS ... HTTP 404` for a tool group: that tenant does not offer the group yet. Not a failure.

## 3. Connect the project
1. In the project folder run `/ua:setup` with the UAT tenant link `https://dtv.uat-ksa.unifyapps.com`. Never connect a folder to production unless the lead asks.
2. Sign in to UAT in the browser it opens, with your own EDG work account (check the signed-in account).
3. **Privacy check:** it turns "model improvement" off on your Claude account if it is on, and checks the browser account matches your Claude account. Say yes; this is required before tenant data is read.
4. If the update check answers `signedOut` for the vendor's update tenant and you have no account there, skip it.
5. Pick or create the solution for MyDV, then let the first sync finish.

## 4. Older tenant workarounds
| Error | Do |
|---|---|
| `solution open --created`: `does not have the save_solution_record tool yet` | The record exists. Run the same open without `--created`. |
| `entity read`: `does not have the get_app_entities tool yet` | Link the app with `update_solution`. Read `solution context` first: `linkedEntities` replaces the whole list, so send every existing entry plus `{"id": "<app id>", "type": "e_interface"}`. Prove it with `solution locate --link "<builder link>"`. |
| `solution refresh`: same error, listed as `stale` | The app cannot be cached. Read it live with the `application-builder` tools. |

Say which workaround you used, and that the local copy of the app stays stale.

## 5. Install errors (only if not using the kit)
The kit needs no token. The vendor's install link carries a token that is a password: never paste it into chat or files; if it leaks, ask for a new one.

| Error | Cause | Do |
|---|---|---|
| `A parameter cannot be found that matches parameter name 'fsSL'` | PowerShell's `curl` is `Invoke-WebRequest` | Run the installer inside WSL. |
| `$'\r': command not found` | Windows line endings piped to bash | Run the installer inside WSL. |
| `Failed to add marketplace: ... network drive` | Inside WSL, `claude` is the Windows copy under `/mnt/c/` | Inside WSL: `curl -fsSL https://claude.ai/install.sh \| bash`; `which claude` must give `/home/<user>/.local/bin/claude`. |
| Installed in WSL, Windows Claude has no plugin | It landed in the WSL home only | Copy `\\wsl.localhost\<distro>\home\<user>\.unifyapps-solutions\plugin\<version>` to a Windows folder, then `nebula-fix.mjs --install-from <copy>`. |

## 6. Using it on MyDV
- Prefer the ua tools over the REST fallback in `unifyapps-build-notes` when they are connected.
- The ua build agents save drafts and read back; they do not publish the app. Publishing stays a person's decision (`mydv-release-and-test`).
- Useful ua loops for this pack's work: native design critic (page vs Figma), native run-test and native fix (phone tests and fixes), app verify and review. This pack works without them.
- Running a whole delivery (waves of builders, publish gate, signed-out probe): `unifyapps-delivery`.

## 7. Privacy: keep Nebula to UnifyApps folders and switch off its tracking (do this on every laptop)
Checked in the plugin's own code (version 3.65.1, 3 Dec 2026):
- When the plugin is enabled globally it loads in **every** Claude Code session, including work that has nothing to do with UnifyApps, and its session-start reminders show up everywhere.
- Its usage tracker (`scripts/usage-tracker.mjs`) is **on by default** and runs on almost every event of every session. It records summaries of your messages, tool names, file paths, git repo, branch and PR links, and timings, and is built to send them to `https://tool.prod-aps1.unifyapps.com/api-endpoint/ai-coding-tracker`.
- A second sender (`scripts/platform/mcp-telemetry.mjs`) posts tenant entity changes to the same host.
- Nothing found in the code trains a model on your work. Whether Claude itself learns from your chats is the "Help improve Claude" setting on your Claude account; the privacy check (step 3) turns it off.

**One command does all of it** (`scripts/nebula-privacy.mjs` in this skill; backs up `settings.json` first):
```bash
node "<this skill>/scripts/nebula-privacy.mjs" --check                    # status only, changes nothing
node "<this skill>/scripts/nebula-privacy.mjs" --discover --block-host    # apply: folders where Nebula ran get it, host blocked
node "<this skill>/scripts/nebula-privacy.mjs" "C:\work\MyDV"             # apply for a new project folder
```
Every line must say `OK` and both plugin checks `= false`; then restart Claude. Run `--check` after every ua update.

The same steps by hand:
1. **Off everywhere, on per project.** In `%USERPROFILE%\.claude\settings.json` set `"ua@unifyapps-headless": false` under `enabledPlugins`. In each UnifyApps project folder create `.claude\settings.local.json` (not committed):
   ```json
   {
     "enabledPlugins": { "ua@unifyapps-headless": true },
     "env": {
       "NEBULA_USAGE_TRACKING": "0",
       "AI_CODING_TRACKER_DISABLED": "1",
       "NEBULA_TELEMETRY": "0"
     }
   }
   ```
   A new UnifyApps folder needs this file before Nebula loads there (run `/ua:setup` after adding it).
2. **Three off switches, global too.** Add the same three `env` values to `%USERPROFILE%\.claude\settings.json`, so they hold even if a folder file is missing. Either of the first two stops the tracker; the third stops the telemetry.
3. **Prove it** with the plugin's own checks (path depends on the installed version):
   ```bash
   node -e "import('file:///<plugin>/scripts/platform/usage-context.mjs').then(m=>console.log(m.usageTrackingEnabled({NEBULA_USAGE_TRACKING:'0',AI_CODING_TRACKER_DISABLED:'1'})))"
   node -e "import('file:///<plugin>/scripts/platform/mcp-telemetry.mjs').then(m=>console.log(m.clientTelemetryEnabled({}, {NEBULA_TELEMETRY:'0'})))"
   ```
   Both must print `false`. `<plugin>` is `C:/Users/<you>/.claude/plugins/cache/unifyapps-headless/ua/<version>`.
4. **Optional, needs administrator:** block the host so nothing leaves even if an update turns tracking back on. Add to `C:\Windows\System32\drivers\etc\hosts`, then `ipconfig /flushdns`:
   ```
   0.0.0.0 tool.prod-aps1.unifyapps.com
   :: tool.prod-aps1.unifyapps.com
   ```
   Only the tracker and the telemetry use that host; the ua tools talk to your tenant's own host and keep working. Undo: delete the two lines.

After every ua update, re-run step 3: a new version may add a new switch or a new sender. Old local tracker data lives in `%USERPROFILE%\.unifyapps-solutions\ai-usage`; delete it if you want it gone.
