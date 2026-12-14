# Admin portal page checklist

Copy per page during an audit:

```
Page: <name> (/preview/<page>)   Width checked: 1440 / 1280 / 1024
[ ] Fills full height, no white gap (top, bottom, sides, between sections)
[ ] Top bar compact, title + actions on one line
[ ] Sidebar pinned at left 0, navy, active item highlighted, collapse works
[ ] No horizontal scroll on page or containers (tables scroll in their card)
[ ] Sections share one left/right edge
[ ] Labels readable (no field keys), dates formatted
[ ] No test/sample data visible
[ ] Empty, loading, error states present
[ ] No dead buttons; every action gives feedback
[ ] Role: page visible only to the right roles
```

## How the layout is built (and where it breaks)
- The shell look (sidebar width and colour, top bar height, gaps) lives in the app's header custom code as CSS layers. Changes there affect every page: re-audit all pages after editing it.
- The sidebar uses the custom navigation module at the large and medium breakpoints. Turn off its hover-to-expand behaviour so it stays pinned; start it expanded.
- A form wrapper set to absolute position covers headings: make it relative.
- A block that sits inside a mobile-only Scrollable disappears on desktop: move it out.
- Chart blocks (line, bar) can render blank when their data comes from a data source; pie and literal rows work. Workaround: bars built from a Repeatable with widths from the data.
- After deleting a page, search the app for references to it (navigation, redirects after MFA or sign-in) and repoint them.
- A side-menu item added by API shows only after it is opened and saved once in Settings > Navigation.
- Page saves have dropped menu items from the draft navigation: compare with the deployed navigation before each publish.
- Pagination: tables with more than 20 rows need it.
