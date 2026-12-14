---
name: android-emulator-testing
description: "Use the Android emulator for fast MyDV iteration on Windows: start and stop an AVD, install the MyDV APK on it, target it with adb when a phone is also connected, take screenshots for Figma parity checks, and watch it live in the /emulator pane. Explains when the emulator is enough (layout, copy, navigation, Figma parity screenshots) and when only the real phone counts (push, biometrics, camera, 3D map, store builds, final sign-off). This skill should be used when no phone is connected, when quick visual checks are needed between builder saves, or when setting up the emulator or the /emulator pane. Triggers include: شغّل الإيميوليتر, جرّب عالإيميوليتر, ما في موبايل موصول, افتح شاشة الإيميوليتر, start the emulator, test on the emulator, no phone connected, open the emulator pane, emulator screenshot."
---

# Android emulator testing (MyDV)

The real phone stays the final check. Use the emulator for fast iteration and for Figma parity screenshots. Rules: `unifyapps-working-rules`. Phone method and TC format: `mydv-test-on-device` (every adb command there works on the emulator too).

## Emulator or phone?
| Check | Emulator | Real phone |
|---|---|---|
| Layout, spacing, copy, icons, tab bar, Figma parity screenshots | Yes | Yes |
| Navigation, forms, validation messages, sign-in and sign-up | Yes | Yes |
| Push delivery and registration, notification permission | No | **Only here** |
| Biometrics, camera and QR, 3D map (WebGL) | No | **Only here** |
| Store build behaviour, OTA arrival, performance | No | **Only here** |
| Ticket sign-off evidence | Only if the ticket is purely visual and the lead accepts it | **Default** |

## 1. Start and stop
```powershell
$sdk = "$env:LOCALAPPDATA\Android\Sdk"
& "$sdk\emulator\emulator.exe" -list-avds
Start-Process "$sdk\emulator\emulator.exe" -ArgumentList '-avd','<avd name>','-no-snapshot-save' -WindowStyle Minimized
adb wait-for-device; adb shell getprop sys.boot_completed   # 1 = ready
adb emu kill                                                # stop
```
No AVD yet: Android Studio > Device Manager > Create device (a recent Pixel, Google Play image, API 34 or newer).

## 2. Target the right device
- Only the emulator connected: plain `adb ...` works.
- Phone and emulator both connected: `adb -e ...` for the emulator, `adb -d ...` for the phone, or `adb -s emulator-5554 ...` (serial from `adb devices`).

## 3. Install and run MyDV
```powershell
adb -e install -r -d "<path>\MyDV-<version>.apk"
adb -e shell am force-stop <pkg>
adb -e shell monkey -p <pkg> -c android.intent.category.LAUNCHER 1
```
Same rules as the phone: open from the launcher, never through `matrix://open?url=`; force-stop and reopen after a publish or OTA. The UnifyApps Preview app on the emulator shows the saved draft, not what testers see.

## 4. Screenshots and screen reading
```powershell
adb -e shell screencap -p /sdcard/s.png; adb -e pull /sdcard/s.png built_<screen>.png; adb -e shell rm /sdcard/s.png
adb -e shell uiautomator dump /sdcard/ui.xml; adb -e pull /sdcard/ui.xml
```
For Figma parity, use the AVD whose screen size is closest to the Figma frame (for example 1080x2400 for a 360x800 frame at 3x) and capture the same state as the frame.

## 5. The /emulator pane (optional mod)
Shows the emulator live beside the chat with Start, Back, Home, Apps, Scroll, a Type field and a button per on-screen element. Install steps: the pack README ("Emulator pane"). In the desktop app it draws a real screenshot only in a local session.

## Emulator quirks
- `adb shell input text` mangles `!`, `&`, quotes and spaces: type special characters on their own call; `%s` = space.
- Night mode can go stale: `adb -e shell cmd uimode night yes` then `no`.
- WebGL (3D map) may not render or may freeze the Preview app: test the map on the phone.
- Google's "choose a phone number" sheet on first focus of a mobile-number field is Android, not a bug.
