# Pages, data sources, bindings, scripts

## Bindings and text
- A `{{ }}` text evaluates only when the block declares its dependencies (the builder does this when you bind through the panel; by API you must add them).
- Changing text by API: delete the block's key in the page's i18n namespace, or the old translated text keeps showing.
- Guard nested reads: `((x['data']||{})['properties']||{})['field']`. One undefined level blanks the block on the phone.
- Empty style values (`{all: ""}`) can break rendering of the whole page: remove them.

## Visibility
- The phone passes real booleans and numbers. Comparisons with the strings `"true"`, `"false"`, `"0"` fail there.
- Nested OR-of-AND conditions with exists/missing checks fail on the phone. Write one flat expression: `{{ (a && b) || c ? 'show' : 'hide' }}` equals `show`.
- On some forms, block visibility expressions did not apply; button `runCondition` expressions do. Test on the phone.

## Data sources
- An automatic data source runs only if a visible block references it directly. Writing to local storage from it is not enough to make it run.
- Automatic page functions created by API may never run: trigger them from a data source's onSuccess or a page action.
- Data-source callbacks (onSuccess/onError on the source itself) do not fire on automatic, periodic or script-triggered runs. Use a `controlDataSource` page action with its own onSuccess actions.
- `runQueryPeriodInterval` is in milliseconds.
- A filter on a multi-record cache object may not filter (the trigger input condition is ignored): find the record by id in code instead of taking the first one.
- Count records: fetch with limit 1 and include total count; read the total.
- Guests: data must come from public sources; private asset download URLs return 401 without a session.

## executeScript
- `e_<id>` inside the script is a snapshot taken when the script starts; its data can be empty.
- `console.log` output is not visible: write debug values to a temporary Typography (`{{ 'DBG ' + ... }}`) and remove it before publishing.
- Its localStorage is the platform store (persists across reloads), not the browser's.

## Events and actions
- Iframe `onMessageReceived`: the message can be a JSON string. Parse first:
  `(function(m){if(typeof m==='string'){try{m=JSON.parse(m)}catch(e){return {type:m}}}return m||{}})(actionContext.message)`.
  The builder canvas does not run iframe message actions; test on the phone.
- Global-page onPageLoad does not run on native. Put the action on each page (or on a shared data source).
- `setTheme` has no effect on native.
- Deep links `matrix://<page-slug>` open a page directly in the Preview app; `matrix://open?url=` signs the user out.
- Some actions are not available on this tenant's platform version even when the public docs list them (for example a push-registration action, biometrics management): check the builder's action list before planning around them.

## Themes
- Use the tenant theme the app is set to. The native app ignores an app-owned copy of a theme and draws a fallback (wrong font and colours).
- Theme changes affect every app on the tenant: ask first.
- The phone caches themes: exit fully and reopen after a change.
- Remove one-off font overrides on blocks; let the theme font apply.

## Auth
- Sign-out = full logout, then replace-navigate to onboarding; clear the app's own "signed out" marker on every sign-in path.
- Idle sign-out: the timer must run on every non-auth page; re-check on app resume.
- Builder canvas or preview sign-in never creates an app session.
- A reset password ends existing sessions; the next sign-in may need an app restart.
