import { test } from 'node:test';
import assert from 'node:assert/strict';
import { render } from './preview.mjs';

const output = render();
const locales = ['de','fr','es','ko','zh-cn','ja','it'];
const routes = ['/', '/guides/actor-calendar/', '/casting-opportunities/'];
for (const locale of locales) test(locale + ' renders three previews with valid same-page language links', () => {
  for (const route of routes) {
    const html = output.get('/' + locale + route);
    assert.ok(html);
    assert.ok(html.includes('<html lang="' + (locale === 'zh-cn' ? 'zh-CN' : locale) + '">'));
    assert.match(html, /name="robots" content="noindex, nofollow"/);
    assert.ok(!/canonical|hreflang|<audio\b/i.test(html));
    assert.equal((html.match(/<h1>/g) || []).length, 1);
    assert.ok(html.includes('lang="en-GB" href="https://actinguk.com' + route + '"'));
    for (const other of locales) {
      assert.ok(output.has('/' + other + route));
      assert.ok(html.includes('href="/' + other + route + '"'));
    }
  }
});
test('preview does not override English pages or produce indexable or audio routes', () => {
  assert.equal(output.size, 21);
  assert.ok(!output.has('/') && !output.has('/sitemap.xml'));
});
