# Release-day checklist (MyDV, UAT)

## Before publish
- [ ] All fixes in this round saved to draft and checked (phone for mobile, `/preview` for web and admin).
- [ ] Last saver on each touched page known; colleagues told.
- [ ] Draft navigation matches deployed navigation (no missing menu or tab items).
- [ ] No debug text left on pages (temporary `DBG` Typography, test banners).
- [ ] No temporary debug fields left in automation responses; password and code logging off.
- [ ] Lead's go (or agreed fix round).

## Publish
- [ ] Published with a short note.
- [ ] Versions list: published = latest saved, your time, nothing on top.
- [ ] Guest pages re-checked after publish.

## Reach the phones
- [ ] Store/test builds in the field: OTA pushed, or new build started.
- [ ] New build: version number = next above the highest ever used; versionCode went up.
- [ ] Testers told the version to install and to force-stop and reopen.
- [ ] Push-dependent tests: testers open Profile or My Requests once after updating.

## After
- [ ] Each fixed item re-tested on the phone with evidence.
- [ ] One Jira comment per ticket with evidence; status moved only where every acceptance criterion passes.
