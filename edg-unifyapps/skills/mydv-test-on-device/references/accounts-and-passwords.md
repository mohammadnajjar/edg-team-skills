# Test accounts, passwords and codes

## Where accounts live
- Your own local file `test_accounts.local.json`, git-ignored, never zipped, never shared in chat. Shape:
```json
{ "accounts": [ { "label": "applicant-1", "email": "<your alias>", "role": "applicant", "notes": "signed up 30 Nov" } ] }
```
- Store the password in the same local file only. Read it from the file when typing it into the phone; never echo it into chat.
- Use plus-aliases of your own work mailbox for new accounts (`name+tc123a@<your domain>`). One alias per test run keeps sign-up tests clean.
- Admin portal role tests: one account per role (Admin, DRL, Leasing, Venture). Same local file.

## Platform password policy (error 5008)
- The platform's listed rules: 8 to 64 characters; upper, lower, digit and special; no sequences (abc, 123); no character repeated more than twice.
- In practice it also refuses **word-like passwords** that meet every rule ("Password is too weak", code 5008). Random 12 to 16 character strings pass.
- App-side checks on Create Account and Set Password should match the platform's rules, and a failed reset must keep the verified state so the user can retry without a new code.
- Signing in right after a password reset can fail until the app is logged out and restarted (the reset ends sessions).
- An account locks after repeated failed sign-ins. Check the store reviewer account is active before a store submission.

## Email codes (OTP)
- Read the code in the test mailbox in your work browser profile. Type it on the phone.
- Never paste a code into chat, Jira, a commit or a screenshot caption. Crop or blur codes in screenshots.

## Sign-in where it cannot run
- `/preview` links do not run app sign-in; a sign-in attempt in a preview tab in the same browser as the builder ends the builder session.
- The builder's Interactive Canvas renders as the signed-in builder user. Clicks there are real actions: take a fresh screenshot before every click, and never click confirm or destructive buttons (a mis-click on Sign out once logged the builder out).
