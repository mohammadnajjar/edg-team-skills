# MyDV brand tokens (from the DTV brand guidelines)

| Token | Value | Use |
|---|---|---|
| Primary navy | `#003594` | Headers, primary buttons, active tab, admin sidebar |
| Teal | `#00C7B1` | Accents, success-like highlights, links in brand areas |
| Orange | `#FF8200` | Call-to-action accents, badges |
| Font | Readex Pro (theme font id `ReadexPro`) | All text, Arabic and Latin |
| Background | Light (white / very light grey) | App is always light; no dark mode on the phone |

Checks:
- On the phone, colours must be hex in the block's custom styles. A `var(--token)` colour paints nothing; some background tokens render dark in conditional styles.
- Font overrides on single blocks drift from the theme. Prefer the theme font; remove one-off overrides.
- Logos: keep clear space; never stretch. App icon and splash use a navy background with the padded DTV logo.
- Status colours: green = done or approved, amber = pending or in review, red = rejected or error. Same colour for the same status on every screen.
