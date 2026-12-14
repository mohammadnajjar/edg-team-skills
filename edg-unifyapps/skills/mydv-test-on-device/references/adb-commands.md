# adb commands for MyDV testing (Windows, PowerShell)

`adb` = `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe` or on PATH. `<pkg>` = the app's package id (read it once with `adb shell pm list packages | Select-String mydv`).

## Device not showing / offline
```powershell
adb kill-server; adb start-server; adb devices
```
- `unauthorized`: unlock the phone, accept the "Allow USB debugging" prompt (tick "Always allow").
- `offline`: replug the cable, switch USB mode to File transfer, toggle USB debugging off and on, then `adb reconnect`.
- Several devices: add `-s <serial>` to every command.
- Wi-Fi debugging (Android 11+): Developer options > Wireless debugging > Pair, then `adb pair <ip:port>` and `adb connect <ip:port>`.

## Install
```powershell
adb install -r -d "<path>\MyDV-<version>.apk"
```
If `adb install` fails or hangs (large APK, some phones):
```powershell
adb push "<path>\MyDV-<version>.apk" /data/local/tmp/mydv.apk
adb shell pm install -r -d /data/local/tmp/mydv.apk
adb shell rm /data/local/tmp/mydv.apk
```
`INSTALL_FAILED_UPDATE_INCOMPATIBLE` (different signature, for example store build vs test APK): `adb uninstall <pkg>` then install.
Check: `adb shell dumpsys package <pkg> | Select-String "versionName|versionCode"`.

## Restart after publish or OTA
```powershell
adb shell am force-stop <pkg>
adb shell monkey -p <pkg> -c android.intent.category.LAUNCHER 1
```

## Evidence
```powershell
adb shell screencap -p /sdcard/s.png; adb pull /sdcard/s.png TC-123-1_home.png; adb shell rm /sdcard/s.png
adb shell screenrecord --time-limit 60 /sdcard/tc.mp4   # Ctrl+C to stop early
adb pull /sdcard/tc.mp4 TC-123-flow.mp4; adb shell rm /sdcard/tc.mp4
```
Git Bash or macOS only: `adb exec-out screencap -p > x.png` is quicker. In PowerShell 5.1 the `>` redirect corrupts the PNG.

## Read the screen
```powershell
adb shell uiautomator dump /sdcard/ui.xml; adb pull /sdcard/ui.xml
```
Search `ui.xml` for the text or the bounds `[x1,y1][x2,y2]` of the region. Zero-width lists and zero-height stacks are the usual cause of a blank region.

## Tap and type
```powershell
adb shell input tap <x> <y>
adb shell input text 'hello'
adb shell input text '!'      # special characters on their own call
adb shell input keyevent 66   # Enter;  4 = Back
```
`input text` mangles `!`, `&`, quotes and spaces inside one string; type them separately (`%s` = space).

## Logs
```powershell
adb logcat -c; adb logcat *:E | Select-String -Pattern "<pkg>|ReactNative"
```

## Android quirks that are not bugs
- First focus on a mobile-number field opens Google's "choose a phone number" sheet.
- Night mode can go stale on the emulator: `adb shell cmd uimode night yes` then `no` to refresh.
