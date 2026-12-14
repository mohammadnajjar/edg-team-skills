---
name: figma-parity-check
description: "Compare a built MyDV page on UnifyApps with its Figma frame and list every difference: layout, spacing, typography, brand colours, copy, icons, states, the bottom tab bar and its active tab, and RTL. Captures the Figma frame (Figma MCP get_screenshot or an exported PNG) and the built page (real phone over adb for mobile, the /preview link for web and admin), puts them side by side, and returns a parity table with a fix list in chat or as a Jira comment. Includes the known phone-vs-builder causes. This skill should be used when building or fixing a page from Figma, before closing a UI ticket, and when someone says the app does not look like the design. Triggers include: قارن مع الفيغما, مش زي الديزاين, طابق الصفحة مع الفيغما, شو الفرق عن التصميم, compare with Figma, match the design, Figma parity, does it look like the design, design review of the page."
---

# Figma parity check

Goal: say exactly where the built page differs from its Figma frame, and how to fix each difference on UnifyApps. Do not edit Figma. Do not edit the app unless the person asked for fixes too.

## 1. Get the two pictures
**Figma frame**
- Figma MCP: parse the link (`figma.com/design/<fileKey>/...?node-id=1-2` gives nodeId `1:2`), then `get_screenshot` for the frame. Use `get_metadata` for exact sizes and `get_variable_defs` for tokens when a value is in doubt. Load the Figma plugin's skills first if the MCP asks for a session.
- No MCP: ask for an exported PNG of the frame (1x or 2x; note which).

**Built page**
- Mobile: the **real phone** (or emulator for layout only) over adb: `adb shell screencap -p /sdcard/s.png; adb pull /sdcard/s.png built_<screen>.png; adb shell rm /sdcard/s.png` (not `exec-out ... >` in PowerShell 5.1: it corrupts the PNG). Install, restart and sign-in steps: `mydv-test-on-device`. The builder canvas and the Preview app are not proof; they render differently from the phone.
- Web and admin: the `/preview/<page>` link at the frame's width. Full-page screenshot.
- Capture the same state as the frame (signed in or guest, empty or filled, the same tab open).

Put them side by side: `python "<this skill's base directory>/scripts/side_by_side.py" <figma.png> <built.png> -o parity_<screen>.png` (scales both to the same height and labels them; needs Pillow). The base directory is shown when the skill loads; in an installed plugin it is under `%USERPROFILE%\.claude\plugins\...\skills\figma-parity-check`.

## 2. Compare, element by element
Walk the frame top to bottom. For each element check, in this order:
1. **Presence and order**: every Figma element exists, in the same order; nothing extra (debug text, placeholder blocks).
2. **Layout and spacing**: alignment, side gutters, gaps between sections, card width, nothing clipped, nothing scrolling sideways.
3. **Typography**: Readex Pro everywhere, size and weight per level, line breaks, truncation.
4. **Colour**: brand tokens (`references/brand-tokens.md`): navy `#003594`, teal `#00C7B1`, orange `#FF8200`. Status chip colours. No dark backgrounds where Figma is light.
5. **Copy**: exact text, case, punctuation. Copy follows the client's voice standards; flag any copy that is ours and not in Figma.
6. **Icons and images**: right icon, size, colour; images load (blank image for guests is a known cause).
7. **States**: empty, loading, error, disabled, success, as drawn in Figma. Check the ones Figma has.
8. **Bottom tab bar**: on every in-app screen, with the correct active tab (`references/tab-bar-rules.md`). Not on sign-in, onboarding or blocking states. Exactly one bar (no double bar).
9. **RTL** (only if the frame is Arabic): mirrored layout, icons that point a direction flipped, numbers and Latin text not broken.

## 3. Find the cause
Before calling a difference a design gap, check `references/native-parity-causes.md`. Most "phone looks wrong" items are a known platform cause with a known fix.

## 4. Output
In chat, or as one Jira comment if asked (follow the working rules: one comment, evidence attached, no ids or interface versions in a client-visible ticket).

```
Screen: <name> (Figma frame <name>) vs <phone model or preview link>
| # | Element | Figma | Built | Result | Fix |
|---|---|---|---|---|---|
| 1 | Header title | Readex Pro 20 semibold, navy | 18 regular, black | ❌ | Set font size/weight in the block's custom styles (phone ignores the panel) |
| 2 | Tab bar | Services active | Home active | ❌ | Active tab = Services for this screen |
| 3 | Empty state | Illustration + text | Text only | ⚠️ | Add image block, visible when list empty |
| 4 | Cards | 16 px gap | 16 px gap | ✅ | |
Summary: 12 ✅, 3 ⚠️, 2 ❌.
Fix list (in order): 1, 2, 3.
Attachments: parity_<screen>.png (side by side), close-ups of each ❌.
```
- ✅ matches, ⚠️ small difference or state not drawn in Figma, ❌ visible mismatch a tester would report.
- Fix list: most visible first; each line says the block and the property to change on UnifyApps, in plain words.
- Annotated screenshots: crop each ❌ region from both images and attach them next to the table (the script's `--crop x,y,w,h` option).
