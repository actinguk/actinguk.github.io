import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { test } from 'node:test';
import { localizeCalendar, route } from './original-layout.mjs';
const root=process.env.SITE_SOURCE || process.cwd();
const source=readFileSync(resolve(root,route.slice(1)),'utf8');
const locales=['de','fr','es','ko','zh-cn','ja','it'];
const links=s=>Array.from(s.matchAll(/href="(https:\/\/www\.[^"]+)"/g),m=>m[1]);
for(const locale of locales) test(locale+' complete original-layout page',()=>{
  const html=localizeCalendar(source,locale);
  assert.match(html,/noindex,nofollow/);
  assert.doesNotMatch(html,/The festival publishes|There is no application|This is the shortlist|calendar-brief-section"><h3>At a glance/);
  assert.deepEqual(links(html),links(source));
  assert.equal((html.match(/class="calendar-brief-section"/g)||[]).length,6);
  assert.doesNotMatch(html,/undefined|<script\b|<audio\b/);
  assert.ok(html.includes('href="/assets/article.css"'));
  for(const alt of locales) assert.ok(html.includes('href="/'+alt+route+'"'));
});
test('blocks stale translation instead of silently using old copy',()=>{
  assert.throws(()=>localizeCalendar(source+'\n','de'),/source changed/);
});
