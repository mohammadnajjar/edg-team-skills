# Phone vs builder: known causes and fixes

The builder canvas and Preview render with web rules; the phone renders React Native. Look up the symptom here before changing the design.

| Symptom on the phone | Cause | Fix |
|---|---|---|
| Border, radius, size or font from the appearance panel ignored | Phone reads the block's custom styles (RN style JSON), not the panel | Put the values in the block's custom CSS / custom styles |
| Button label or icon wrong colour | Top-level `color` on a button is ignored | Set `text.color` and `startIcon.color` in the button's custom styles |
| Colour missing (transparent) | `var(--token)` colours paint nothing | Use hex |
| Light background shows dark navy | Some background tokens resolve dark in conditional styles | Use a `{custom: "#hex"}` colour |
| Size ignored | `"18px"` string in custom styles | Use the number `18` |
| `border: "1.5px solid #x"` ignored | CSS shorthand not supported | Separate `borderWidth`, `borderColor`, `borderStyle` |
| Background image hidden | Background colour and image on one block: colour wins | Put the image on an absolute child |
| SVG background blank | SVG backgrounds do not draw | Use PNG |
| Images blank for guests | Private asset download path returns 401 without a session | Use the public asset path on guest pages |
| Two tab bars | Page footer bar + native bar | Footer bar visible on web only |
| Page cut off, no scroll | No scroll host | Add a Scrollable under the page root |
| List inside Scrollable or Tabs draws nothing | Nested scroll | Turn off the inner list's scroll |
| Tabs collapse to 0 height | Tabs in a column need a bounded height | Give a fixed height or flex 1 on the layout |
| List 40 px wide / region blank with good data | Repeatable with no width, Stack with min-height full + overflow hidden | Width 100% / flex 1; read element bounds from `uiautomator dump` first |
| Horizontal chips stretch over the page | Horizontal scroll grows | `flexGrow: 0`, `flexShrink: 0` |
| Card in a row ignores its % width | Card with onClick and no onLongPress | Wrap the card in a Stack that holds the width |
| Fixed-height or h-full cards overlap | Fixed px heights in list cards | Let content size the card |
| Block hidden when it should show | Visibility compares with text "true"/"false"/"0" but the phone has real booleans/numbers; or nested OR-of-AND with exists checks | One flat condition: `{{ cond ? 'show' : 'hide' }}` equals `show` |
| Data never loads on the phone | Automatic page function or data source did not run | Trigger it from a data source's onSuccess or a page action; reference it from a visible block |
| Whole page renders blank | Empty style value (`{all: ""}`) or unguarded binding | Remove empty styles; guard reads `((x['data']||{})['properties']||{})` |
| Wrong font (Roboto) or purple theme | App-owned copy of a theme ignored on native | Point the app at the tenant theme |
| Old look after a fix | Phone caches pages and themes; store builds bundle pages | Force-stop and reopen; OTA or new build for store installs |
| onPageLoad of the global page or setTheme does nothing | Not run on native | Move the action to each page or a data source |

Debug trick: temporarily set a Typography to `{{ 'DBG ' + <value> }}`, read it on the phone (screenshot or `uiautomator dump`), then remove it before publishing.
