---
name: figma-to-unifyapps-build
description: "Build a Figma design into a UnifyApps no-code app and prove it matches, page by page: read the frames, plan one shared shell (sidebar module, header, layout), put colours and shadows where the platform lets you, bind each page to real objects and automations, then walk every page in the browser against its frame and against its acceptance criteria. Lists what no-code blocks cannot match so it is agreed with the client before it is promised. Use when a project has Figma screens to build on UnifyApps (web or admin), when a design changed, or before a demo or UAT. Triggers: ابني التصميم من فيغما على يونيفاي, طابق الصفحات مع الفيغما, اختبر الصفحات, build the Figma on UnifyApps, match the design, page walk, design parity on a no-code app."
---

# Figma to UnifyApps: build, match, test

For MyDV mobile screens use `figma-parity-check` (phone, native causes). This skill is for **web and admin apps** built from Figma frames with UnifyApps blocks, and for the test walk that proves the result.

## 1. Plan before the first page

1. **List the frames** (Figma MCP `get_metadata`, `get_screenshot`; never guess from a name). One row per frame: page name, URL path, data it shows, actions on it, acceptance criteria.
2. **Find the shared shell** and build it once as a **module** that every page embeds: sidebar (flush full-height rail, not a floating card unless the frame says so), header with search and bell, page root padding 0, content column padding from the frame. A fix to the shell then lands on every page.
3. **Fix the page tree and path parameters first** (`/requests/:requestId/review`). Pages that read a path parameter break if the tree is flattened. Read the page paths back after every parallel build.
4. **Colours and type:** if the app has no theme of its own, put the hex values in block custom CSS from one shared stylesheet snippet, not per block. Tenant themes affect every app on the tenant: ask before changing one.
5. **Agree the gaps (section 3) with the lead before the build**, not after the demo.

## 2. Build order that works

1. Shell module and one page end to end (data bound, actions wired, Arabic and RTL if asked).
2. Compare it with its frame (section 4). Fix the shell.
3. Only then fan out the remaining pages, one builder per page group, never two builders on one app save at the same time.
4. Bind to real objects and automations as soon as they exist; sample data in page variables is only a first step and is written in the project notes as such.
5. After every wave: page paths read back, shell present on every page, no page still on sample data without a note.

## 3. What no-code blocks usually cannot match (say it early)

Check each against the builder's block list for the tenant version; the list moves.

- KPI icon tiles and small delta lines under a number.
- Two-line first table column (title plus sub-line), icons inside status pills.
- Notification lists grouped by day, global search behaviour, live badge counts on the sidebar.
- Exact shadows and gradients on cards (soft shadow, 16 px radius, pill chips are possible through custom CSS; gradients on a card rail usually are).
- Hover states and transitions the frame shows as motion.

For each: choose **drop**, **approximate** (say how) or **code app** (Code Builder, more effort, full control). Write the decision in the project notes so a tester does not log it as a defect.

## 4. The page walk (the test)

For every page, in the browser (Playwright MCP for signed-out; the Chrome extension for signed-in, and say which you used), at the frame's width:

| Check | Pass when |
|---|---|
| Layout | Shell present, no white gaps, no sideways scroll, one left and right edge |
| Frame match | Spacing, type size, colour, radius, chip and table styles close to the frame; every difference listed or agreed in section 3 |
| Data | Real rows from the real object, counts match a read of the object; empty and error states shown |
| Actions | Each button does what the acceptance criterion says; a refused action (a guardrail, a clash) shows the refusal text |
| Paths | Deep link to the page with its parameters opens the right record |
| Language | Arabic and RTL if in scope: mirrored layout, numbers and Latin names unbroken |
| Roles | The page is open to the roles in the spec and closed to the others |
| Console | No page errors, no failed calls (read the network list) |

Save one screenshot per page and one line per check. Failures go to the owner as a short list: page, check, what you saw, what the frame or the criterion says.

The agent `uat-walkthrough-tester` does this walk and returns the table.

## 5. Rules

- UAT only. Save drafts; publishing is a person's decision (`unifyapps-working-rules`).
- Test data only: test rows are marked (`TEST-` ids) so they can be reset.
- No ids, versions or credentials in anything the client reads.
- A frame is the reference until the lead says otherwise. Do not "improve" it silently; list the difference.

## Related

`figma-parity-check` and `figma-parity-reviewer` (mobile), `unifyapps-delivery` (publish gate, signed-out probe), `golden-path-regression` (the data behind the pages), `unifyapps-build-notes`.
