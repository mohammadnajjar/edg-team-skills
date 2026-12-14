# Signed-out probe (Playwright MCP)

Use `mcp__plugin_ua_playwright__browser_run_code_unsafe`. The Playwright browser is not signed in to the tenant, so it sees what a visitor sees. Use a fake or low-value id for the wrong secret: wrong attempts count toward the 15-minute lockout.

## Load check (any app)
```js
async (page) => {
  const st = {}; let navs = 0; const errs = [];
  page.on('pageerror', e => errs.push(String(e).slice(0, 150)));
  page.on('framenavigated', f => { if (f === page.mainFrame()) navs++; });
  page.on('response', r => { const u = r.url(); if (u.includes('execute/node')) {
    const k = (u.includes('/api-endpoint/external/') ? 'ext' : 'int') + r.status(); st[k] = (st[k] || 0) + 1; } });
  await page.goto('https://<APP-ID>-edi.tensor-prod.unifyapps.com/');
  await page.waitForTimeout(15000);
  return { st, navs, errs, text: (await page.locator('body').innerText()).slice(0, 160) };
}
```
Pass: `st` has only `ext200`, `navs` is 2 or less, `errs` is empty. Any `int401` means the app is not PUBLIC.

## Wrong-secret check (email/password app)
```js
async (page) => {
  const log = [];
  page.on('response', async r => { if (r.url().includes('execute/node')) {
    let b = ''; try { b = (await r.text()).slice(0, 140); } catch (e) {}
    log.push(r.status() + ' ' + b); } });
  await page.goto('https://<APP-ID>-edi.tensor-prod.unifyapps.com/login');
  await page.waitForTimeout(10000);
  await page.getByRole('textbox', { name: /email|البريد/i }).first().fill('probe.signedout@example.invalid');
  await page.getByRole('textbox', { name: /password|كلمة المرور/i }).first().fill('not-a-real-password');
  await page.getByRole('textbox', { name: /password|كلمة المرور/i }).first().press('Enter');
  await page.waitForTimeout(8000);
  return log.slice(-2);
}
```
Pass: the last call answers `200` with `"ok":false` and the page shows the refusal.

For PIN pads, click the digit buttons (`getByRole('button', { name: '0', exact: true })`) then Sign in, and read the same response body.
