import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';
const src = fs.readFileSync(new URL('../assets/jobs-expiry.js', import.meta.url), 'utf8');
const expires = (value) => ({
  isConnected: true,
  getAttribute: () => value,
  remove() { this.isConnected = false; }
});
function harness(start, nodes) {
  let now = Date.parse(start), delay = null, pending = null;
  const listeners = {};
  const document = {
    getElementById: () => null,
    querySelector: () => null,
    querySelectorAll: (selector) => {
      assert.equal(selector, 'article[data-job-expires]');
      return nodes;
    },
    addEventListener: (name, cb) => { listeners[name] = cb; }
  };
  const window = { addEventListener: (name, cb) => { listeners[name] = cb; }};
  vm.runInNewContext(src, {document, window, Date: {now: () => now, parse: Date.parse},
    setTimeout: (cb, n) => { delay = n; pending = cb; return 1; },
    clearTimeout: () => { pending = null; delay = null; }
  });
  return { delay: () => delay, advance: (iso, event) => { now = Date.parse(iso); (event ? listeners[event] : pending)(); }};
}

test('removes expired cards at the exact instant, both on load and while page is open', () => {
  const already = expires('2026-12-13T21:00:00Z');
  const next = expires('2026-12-13T22:00:00Z');
  const later = expires('2026-12-14T10:00:00Z');
  const h = harness('2026-12-13T21:59:59Z', [already, next, later]);
  assert.equal(already.isConnected, false);
  assert.equal(next.isConnected, true);
  assert.equal(h.delay(), 1000);
  h.advance('2026-12-13T22:00:00Z');
  assert.equal(next.isConnected, false);
  assert.equal(later.isConnected, true);
  h.advance('2026-12-14T10:00:01Z', 'visibilitychange');
  assert.equal(later.isConnected, false);
  assert.equal(h.delay(), null);
});

test('browser cold-return rescan and timer overflow protection', () => {
  const far = expires('2027-02-19T00:00:00Z');
  const h = harness('2026-12-13T00:00:00Z', [far]);
  assert.equal(h.delay(), 2147483647);
  h.advance('2027-02-20T00:00:00Z', 'pageshow');
  assert.equal(far.isConnected, false);
});
