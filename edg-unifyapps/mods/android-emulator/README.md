# android-emulator (Claude Code mod)

`/emulator` opens a pane beside the chat with the Android emulator screen, refreshed every 2 seconds. Buttons: Start, Refresh, Auto on/off, Back, Home, Apps, Scroll up/down, a Type field, and one button per on-screen element (read with uiautomator) that taps it. Internal to EDG; by Mohammad Najjar.

## Install (Windows)
1. Android Studio with an AVD (Device Manager), SDK at `%LOCALAPPDATA%\Android\Sdk`.
2. Copy the helper script to its fixed place:
   ```powershell
   New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\edg-emulator" | Out-Null
   Copy-Item "<pack folder>\mods\android-emulator\bin\emu.ps1" "$env:USERPROFILE\.claude\edg-emulator\"
   ```
   (Or set `EDG_EMU_SCRIPT` to the script's full path.) Optional: `EDG_EMU_AVD` = the AVD name Start should boot; default is the first AVD listed.
3. In Claude Code: `/plugin install android-emulator@edg-skills`, then restart.
4. Type `/emulator`.

## Where it draws
- Terminal: a low-resolution half-block picture. Desktop app: a real screenshot, but only in a **local** session (New session > This computer); a remote-control view of a terminal session shows no mod panes.
- Fallback for any browser: `node "<pack folder>\mods\android-emulator\web\server.mjs"` then open `http://localhost:8799` (click = tap, drag = swipe, wheel = scroll). Local only.
- The picture is not clickable in the pane; use the element buttons or the web fallback.
