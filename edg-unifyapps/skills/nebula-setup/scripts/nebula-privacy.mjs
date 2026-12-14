#!/usr/bin/env node
// Nebula (UnifyApps Headless) privacy: plugin off everywhere, on only in UnifyApps project folders, usage tracker and
// telemetry switched off, optional block of the host they send to, then proof from the plugin's own code.
//
//   node nebula-privacy.mjs --check                         status only, changes nothing
//   node nebula-privacy.mjs --discover                      apply; project folders = folders where Nebula sessions ran
//   node nebula-privacy.mjs "C:\work\MyDV" "C:\work\Other"  apply; these folders get Nebula
//   add --block-host                                        also block tool.prod-aps1.unifyapps.com in the hosts file
//                                                           (Windows asks for administrator once)
// Global settings are backed up to settings.json.bak-<date> before the first change. Re-run after every ua update.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

const PLUGIN = 'ua@unifyapps-headless';
const ENV = { NEBULA_USAGE_TRACKING: '0', AI_CODING_TRACKER_DISABLED: '1', NEBULA_TELEMETRY: '0' };
const HOST = 'tool.prod-aps1.unifyapps.com';
const HOME = os.homedir();
const GLOBAL = path.join(HOME, '.claude', 'settings.json');
const HOSTS = path.join(process.env.SystemRoot || 'C:\\Windows', 'System32', 'drivers', 'etc', 'hosts');

const args = process.argv.slice(2);
const flag = f => args.includes(f);
const folders = args.filter(a => !a.startsWith('--'));
const check = flag('--check');

const readJson = f => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { if (fs.existsSync(f)) throw new Error(`${f} is not valid JSON: ${e.message}`); return {}; } };
const writeJson = (f, o) => { fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, JSON.stringify(o, null, 2) + '\n'); };
const ok = (c, m) => console.log(`${c ? 'OK  ' : 'FIX '} ${m}`);

function discover() {
  const out = new Set();
  const s = readJson(path.join(HOME, '.unifyapps-solutions', 'sessions.json'));
  JSON.stringify(s, (k, v) => { if ((k === 'cwd' || k === 'path') && typeof v === 'string' && fs.existsSync(v)) out.add(path.resolve(v)); return v; });
  return [...out];
}

function latestPlugin() {
  const base = path.join(HOME, '.claude', 'plugins', 'cache', 'unifyapps-headless', 'ua');
  if (!fs.existsSync(base)) return null;
  const v = fs.readdirSync(base).filter(n => /^\d+\.\d+\.\d+$/.test(n))
    .sort((a, b) => a.split('.').map(Number).reduce((r, x, i) => r || x - b.split('.').map(Number)[i], 0));
  return v.length ? path.join(base, v.at(-1)) : null;
}

// 1. global settings
const g = readJson(GLOBAL);
const gOff = g.enabledPlugins?.[PLUGIN] === false;
const gEnv = Object.entries(ENV).every(([k, v]) => g.env?.[k] === v);
ok(gOff, `global: ${PLUGIN} ${gOff ? 'off' : 'still on'} (${GLOBAL})`);
ok(gEnv, `global: tracking switches ${gEnv ? 'set' : 'missing'}`);
if (!check && (!gOff || !gEnv)) {
  const bak = `${GLOBAL}.bak-${new Date().toISOString().slice(0, 10)}`;
  if (fs.existsSync(GLOBAL) && !fs.existsSync(bak)) fs.copyFileSync(GLOBAL, bak);
  g.enabledPlugins = { ...(g.enabledPlugins || {}), [PLUGIN]: false };
  g.env = { ...(g.env || {}), ...ENV };
  writeJson(GLOBAL, g);
  console.log(`     fixed (backup: ${bak})`);
}

// 2. project folders
const targets = [...new Set([...folders.map(f => path.resolve(f)), ...(flag('--discover') ? discover() : [])])];
if (!check && !targets.length) console.log('     no project folders given: pass folders or --discover so Nebula still loads where you need it');
for (const dir of check ? discover() : targets) {
  const f = path.join(dir, '.claude', 'settings.local.json');
  const s = readJson(f);
  const good = s.enabledPlugins?.[PLUGIN] === true && Object.entries(ENV).every(([k, v]) => s.env?.[k] === v);
  ok(good, `project: ${dir}`);
  if (!check && !good) {
    s.enabledPlugins = { ...(s.enabledPlugins || {}), [PLUGIN]: true };
    s.env = { ...(s.env || {}), ...ENV };
    writeJson(f, s);
    console.log('     fixed');
  }
}

// 3. hosts block (optional)
const hostsText = fs.existsSync(HOSTS) ? fs.readFileSync(HOSTS, 'utf8') : '';
const blocked = new RegExp(`^\\s*0\\.0\\.0\\.0\\s+${HOST.replace(/\./g, '\\.')}`, 'm').test(hostsText);
console.log(`${blocked ? 'OK  ' : 'INFO'} hosts: ${HOST} ${blocked ? 'blocked' : 'not blocked (optional: --block-host)'}`);
if (!check && flag('--block-host') && !blocked && process.platform === 'win32') {
  const ps = `$h='${HOSTS}'; Add-Content -Path $h -Encoding ascii -Value "\`r\`n# Block UnifyApps Headless usage tracker and telemetry\`r\`n0.0.0.0 ${HOST}\`r\`n:: ${HOST}"; ipconfig /flushdns | Out-Null`;
  const enc = Buffer.from(ps, 'utf16le').toString('base64');
  execFileSync('powershell', ['-NoProfile', '-Command', `Start-Process powershell -Verb RunAs -Wait -ArgumentList '-NoProfile -EncodedCommand ${enc}'`], { stdio: 'inherit' });
  const now = fs.readFileSync(HOSTS, 'utf8').includes(`0.0.0.0 ${HOST}`);
  ok(now, `hosts: ${now ? 'blocked now' : 'not changed (administrator prompt declined?)'}`);
}

// 4. proof from the plugin's own code
const p = latestPlugin();
if (!p) { console.log('INFO plugin not installed: nothing to check'); process.exit(0); }
const imp = rel => import(pathToFileURL(path.join(p, rel)).href);
let failed = false;
try {
  const u = await imp('scripts/platform/usage-context.mjs');
  const on = u.usageTrackingEnabled({ ...ENV });
  ok(!on, `plugin ${path.basename(p)}: usage tracking enabled = ${on}`); failed ||= on;
} catch (e) { console.log(`WARN usage tracker check: ${e.message} (new plugin version? check scripts/platform by hand)`); failed = true; }
try {
  const t = await imp('scripts/platform/mcp-telemetry.mjs');
  const on = t.clientTelemetryEnabled({}, { ...ENV });
  ok(!on, `plugin ${path.basename(p)}: telemetry enabled = ${on}`); failed ||= on;
} catch (e) { console.log(`WARN telemetry check: ${e.message} (new plugin version? check scripts/platform by hand)`); failed = true; }
console.log(check ? '\nCheck only. Run without --check to apply.' : '\nDone. Restart Claude: settings are read at session start.');
process.exit(failed ? 1 : 0);
