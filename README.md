# EDG Team Skills (one pack)

Everything the Easy Data Group team uses with Claude Code and Codex, in one folder. Internal to EDG.

## What's inside

| Folder | Plugin | For |
|---|---|---|
| `edg-unifyapps/` | `edg-unifyapps` | UnifyApps and MyDV: working rules, release and testing (phone, emulator, Figma parity), Nebula setup and privacy, automation design, delivery playbook, DTV documents, Confluence meeting notes, admin portal standards. 12 skills, 3 agents. Details: `edg-unifyapps/README.md` |
| `edg-work/` | `edg-work` | All EDG work: RFP to proposal (compliance matrix + branded proposal), proposal-reviewer agent, client minutes of meeting (from the Meeting Assistant app or notes), monthly Zoho timesheet from evidence. 3 skills, 1 agent. Details: `edg-work/README.md` |
| `edg-unifyapps/mods/android-emulator/` | `android-emulator` (optional) | `/emulator` pane with the Android emulator screen live |
| `kit/nebula-windows-kit.zip` | (installer, not a plugin) | Nebula (UnifyApps Headless) 3.65.1 for Windows with the fixes and the privacy script. Only for people who build on UnifyApps |

## Install

1. If you installed an older EDG pack, remove it first (only the ones you have):
   ```
   /plugin uninstall edg-unifyapps@edg-unifyapps-skills
   /plugin marketplace remove edg-unifyapps-skills
   /plugin uninstall edg-team@edg-team-skills
   ```
2. Unzip `EDG_Team_Skills_INTERNAL.zip` to `C:\Users\<you>\`, which gives `C:\Users\<you>\EDG_Team_Skills` (check `.claude-plugin` is directly inside it).
3. In Claude Code (full literal path):
   ```
   /plugin marketplace add C:\Users\<you>\EDG_Team_Skills
   /plugin install edg-work@edg-skills
   /plugin install edg-unifyapps@edg-skills
   ```
   Install `edg-unifyapps` only if you work on UnifyApps / MyDV. Optional: `/plugin install android-emulator@edg-skills`.
4. Restart Claude Code. Skills show as `edg-work:<skill>` and `edg-unifyapps:<skill>`.
5. UnifyApps builders: set up Nebula from `kit\nebula-windows-kit.zip` (steps in `edg-unifyapps/README.md`, "Set up Nebula"). The installer switches Nebula's tracking off; then turn Nebula on only in your project folders.
6. Update later: replace the folder, then `/plugin marketplace update edg-skills`.

## Install in Codex

Same skills, same files. Either:
- Run `powershell -File codex\install.ps1` (links every skill into `~/.agents/skills` and copies the 7 agents from `.codex/agents/` into `~/.codex/agents`), or
- `codex plugin marketplace add C:\Users\<you>\EDG_Team_Skills`, then install `edg-work` / `edg-unifyapps` (marketplace file: `.agents/plugins/marketplace.json`).

Restart Codex. `AGENTS.md` explains how agent briefs map to Codex. The Claude Code install above is unchanged.

**Needs:** Python 3 with `pip install python-docx pymupdf openpyxl pillow markdown`; Microsoft Word (PDF export). UnifyApps work also needs Node.js LTS, Git, Android platform-tools (`adb`), the Figma MCP, and your EDG work browser profile.

## Safety
- Internal only: never share this pack or quote its lessons to a client (they name past EDG clients).
- No passwords, keys, tokens or test accounts in this pack, in chat, specs, documents or the timesheet.
- Nebula loads only in UnifyApps project folders, with its usage tracker and telemetry off on every laptop.
- Client files are built with the leak check and refuse `[[fill-ins]]`.
