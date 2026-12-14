# Bottom tab bar rules (MyDV)

Tabs: Home, Services, My requests, Notifications (or Map in builds where Map replaced Alerts), Profile. Check the current Figma for the live tab set.

## Where the bar must show
Every in-app screen, signed in or guest, including detail and form screens.

## Active tab by screen group (Figma screen codes)
| Screen group | Active tab |
|---|---|
| Home (M-08, M-09) | Home |
| Services, catalogue, apply forms, DRL, spaces, programmes (M-10..M-25, M-32..M-42), staff screens (S-01..S-09) | Services |
| My requests list and request detail (M-26..M-31, M-47d) | My requests |
| Notifications list (M-44) | Notifications |
| Profile, settings, legal, account (M-44b, M-45..M-46b, M-48) | Profile |

If the codes have moved in Figma, use the rule behind them: the active tab is the module the screen belongs to.

## Where the bar must NOT show
Sign-in, sign-up and onboarding (M-01..M-07d), lock-screen push, delete-account modal, session expired, update required, maintenance, permission prompts.

## Common built-page faults
- Two bars on the phone: the page's own footer bar plus the native tab bar. Show the page footer bar on web only (visibility on device type).
- Detail pages highlight no tab or the wrong one: on some builds this is a platform limit of the native bar; record it as ⚠️ with that note rather than a page fix.
- Bar covers the last list item: add bottom padding equal to the bar height inside the scroll host.
