---
name: admin-portal-ui-standards
description: "UI and build standards for the MyDV admin portal on UnifyApps: full window height with no white gaps, compact top bar, pinned navy sidebar with a collapse button, no sideways scrolling, one left and right edge per page, page-by-page audit on the /preview link before stopping, role-based page access (Admin, DRL, Leasing, Venture, Marketing planned) and the audit log. This skill should be used when building, fixing or reviewing any admin portal page, menu or role, and before asking to publish the admin portal. Triggers include: الأدمن بورتال, صفحة الأدمن, في فراغ أبيض, السايدبار, الصلاحيات بالأدمن, admin portal, admin page layout, white gap, sidebar, admin roles, page permissions."
---

# Admin portal UI standards

Rules: `unifyapps-working-rules`. Test only on `/preview/<page>`.

## 1. The bar every page must meet
1. **Full height, no white gaps.** The app fills the window at every width; no strip of white under, beside or between sections.
2. **Compact top bar.** One line: page title on the start side, page actions on the end side. No tall banner.
3. **Sidebar.** Pinned, navy (`#003594`), labelled items, a collapse button; it sits at left 0 with no gap. Menu grouped (for example Overview, Requests, Catalogue, Content, Operations).
4. **No sideways scroll** on the page or any container. Wide tables scroll inside their own card.
5. **One edge.** All sections share the same left and right edge and gutter.
6. **Readable labels.** Field and column labels in plain words, not field keys.
7. **Real data.** Dashboards show real counts; no sample or test records visible (hide them, do not delete).
8. **States.** Every table and list has an empty state; actions show loading and success or error feedback.
9. **No dead buttons.** A button that does nothing is hidden until it works.

## 2. Audit before stopping
1. After any admin change, screenshot **every** page on `/preview` (not only the one you touched): shared header code and navigation affect all pages.
2. For each page check items 1 to 9 above. Write the issues as a list: page, issue, fix.
3. Fix all of them, re-screenshot, repeat until the list is empty.
4. Batch, then ask once to publish. After publish, check saved == published and the navigation is complete.

Checklist and layout notes: `references/admin-checklist.md`.

## 3. Roles and page access
- Roles: **Admin** (all pages), **DRL**, **Leasing**, **Venture** (their own pages), **Marketing** (planned, content pages). Dashboard open to every role.
- Page permissions lock out anyone without a role the moment they are published. **Before publishing permission changes, give every existing admin the Admin role**, then sign in with one test account per role and check each sees only its pages.
- Page permissions hide pages; they do not protect data. Data sources and automations need their own permission checks.
- Admins manage admins: role assignment happens from the Users and Roles page, not by hand in the platform.

## 4. Audit log
- Admin and security-relevant changes (sign-up, password reset, settings, legal documents, user and role changes, account deletions, integration sync errors) write one row to the audit log through the audit writer automation, called asynchronously with "continue on error" so it never blocks the user action.
- The writer masks passwords, codes, tokens and 4 to 8 digit numbers. Never log raw request bodies.
- Failed sign-ins and the platform login page cannot be logged from the app.
