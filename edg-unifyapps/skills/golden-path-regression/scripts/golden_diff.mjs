// Generic golden-path diff. Pure: no tenant access, no dependencies.
//
//   node golden_diff.mjs <actual.json> <expected.json>
//
// expected.json = { "name": "...", "checks": [ <check>, ... ] }
// Each check has a "name", a "path" into actual.json, and exactly one assertion:
//   { "name": "status",       "path": "request.status",          "equals": "ready" }
//   { "name": "margin rank 1","path": "options[0].margin_pct",   "approx": 64.22, "tolerance": 0.1 }
//   { "name": "option count", "path": "options",                 "length": 3 }
//   { "name": "names in order","path": "options[*].name",        "equals": ["A", "B", "C"] }
//   { "name": "reject keys",  "path": "rejects[*].rule_key",     "sameSet": ["margin_floor"] }
//   { "name": "no strays",    "path": "strays",                  "empty": true }
//
// Paths: dot for fields, [n] for an array index, [*] to map over every item.
// "equals" compares deep and exactly (numbers exactly: use "approx" for anything computed).
// "sameSet" ignores order and repeats. "length" works on arrays and strings.
//
// Exit codes: 0 every check passed, 1 at least one failed, 2 usage or file error.
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export function getPath(obj, p) {
  const parts = String(p).replace(/\[(\d+|\*)\]/g, '.[$1]').split('.').filter(Boolean);
  let cur = [obj];
  let mapped = false;
  for (const part of parts) {
    if (part === '[*]') {
      cur = cur.flatMap((v) => (Array.isArray(v) ? v : []));
      mapped = true;
    } else if (/^\[\d+\]$/.test(part)) {
      const i = Number(part.slice(1, -1));
      cur = cur.map((v) => (Array.isArray(v) ? v[i] : undefined));
    } else {
      cur = cur.map((v) => (v === null || v === undefined ? undefined : v[part]));
    }
  }
  return mapped ? cur : cur[0];
}

const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const show = (v) => (v === undefined ? 'missing' : JSON.stringify(v));

export function diff(actual, expected) {
  const checks = [];
  for (const c of expected.checks || []) {
    const got = getPath(actual, c.path);
    let ok;
    let detail;
    if ('equals' in c) {
      ok = same(got, c.equals);
      detail = `expected ${show(c.equals)}, got ${show(got)}`;
    } else if ('approx' in c) {
      const tol = Number(c.tolerance ?? 0);
      const n = Number(got);
      ok = got !== undefined && got !== null && Number.isFinite(n) && Math.abs(n - c.approx) <= tol + 1e-9;
      detail = `expected ${c.approx} +/- ${tol}, got ${show(got)}`;
    } else if ('length' in c) {
      const len = got === undefined || got === null ? undefined : got.length;
      ok = len === c.length;
      detail = `expected length ${c.length}, got ${len === undefined ? 'missing' : len}`;
    } else if ('sameSet' in c) {
      const a = [...new Set(Array.isArray(got) ? got : [])].sort();
      const b = [...new Set(c.sameSet)].sort();
      ok = Array.isArray(got) && same(a, b);
      detail = `expected set ${show(b)}, got ${show(a)}`;
    } else if ('empty' in c) {
      const isEmpty = got === undefined || got === null || (Array.isArray(got) && got.length === 0);
      ok = isEmpty === !!c.empty;
      detail = `expected ${c.empty ? 'empty' : 'not empty'}, got ${show(got)}`;
    } else {
      ok = false;
      detail = 'check has no assertion (equals, approx, length, sameSet or empty)';
    }
    checks.push({ name: c.name || c.path, ok, detail });
  }
  return { pass: checks.length > 0 && checks.every((c) => c.ok), checks };
}

export function printResult(res, out = console.log) {
  for (const c of res.checks) out(`${c.ok ? 'PASS' : 'FAIL'}  ${c.name}  (${c.detail})`);
  const failed = res.checks.filter((c) => !c.ok).length;
  out(res.pass ? `GOLDEN PASS: ${res.checks.length} checks` : `GOLDEN FAIL: ${failed} of ${res.checks.length} checks failed`);
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const [actualPath, expectedPath] = process.argv.slice(2);
  if (!actualPath || !expectedPath) {
    console.error('usage: node golden_diff.mjs <actual.json> <expected.json>');
    process.exit(2);
  }
  try {
    const res = diff(JSON.parse(readFileSync(actualPath, 'utf8')), JSON.parse(readFileSync(expectedPath, 'utf8')));
    printResult(res);
    process.exit(res.pass ? 0 : 1);
  } catch (e) {
    console.error(`ERROR ${e.message}`);
    process.exit(2);
  }
}
