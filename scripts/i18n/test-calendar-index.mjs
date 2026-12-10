import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import test from 'node:test';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {extract,render,LOCALES} from './calendar-index-locale.mjs';
const repo=process.env.ACTINGUK_SOURCE||fileURLToPath(new URL('../../',import.meta.url));
const html=readFileSync(resolve(repo,'guides/actor-calendar/index.html'),'utf8'), data=readFileSync(resolve(repo,'content/actor-calendar.json'),'utf8');
const base=extract(html,data);
const fixture=(locale='de')=>{
 const pack=structuredClone(base);pack.locale=locale;
 // Test translations are intentionally synthetic and MUST NOT be published.
 for(const [id,r] of Object.entries(pack.entries)){r.title='TEST <'+r.title+'>';r.summary='TEST '+r.summary;}
 pack.ui.title='TEST Kalender'; pack.ui.headline='TEST Termine'; pack.ui.timeLocal='{0} britische Ortszeit';pack.ui.intro='Alle Daten: {0}.';
 pack.ui.count_one='{count} Eintrag';pack.ui.count_other='{count} Einträge'; pack.ui.count_empty='Keine Ergebnisse.';
 return pack;
};
const matches=(text,re,index=0)=>[...text.matchAll(re)].map(x=>x[index]);
test('All entries, immutable targets, IDs, dates, filtering attrs and .ics through all target locales',()=>{
 for(const locale of LOCALES){
  const out=render(html,data,fixture(locale));
  assert.equal(matches(out,/<li class="calendar-event"/g).length,Object.keys(base.entries).length);
  assert.deepEqual(matches(out,/\b(?:href|data-type|data-until|id|datetime)="[^"]*"/g),matches(html,/\b(?:href|data-type|data-until|id|datetime)="[^"]*"/g));
  assert.match(out,/<a class="cta" href="\/guides\/actor-calendar\/calendar.ics" download="acting-uk-actor-calendar.ics"/);
  assert.match(out,/data-calendar-type/);assert.match(out,/data-calendar-past/);assert.match(out,/aria-live="polite"/);
  assert.match(out,/TEST &lt;/);assert.doesNotMatch(out,/TEST </);
  assert.match(out,new RegExp('<html lang="'+locale+'">'));
  assert.match(out,/data-status-empty="Keine Ergebnisse\."/);
  assert.match(out,/\/assets\/actor-calendar-locale\.js\?v=1/);
 }
});
test('month chapters and headings are formatted as the selected locale',()=>{
 const out=render(html,data,fixture());
 const day=JSON.parse(data).entries[0].date, id=day.slice(0,7);
 const ref=new Date(day+'T12:00:00Z');
 const month=new Intl.DateTimeFormat('de',{year:'numeric',month:'long',timeZone:'UTC'}).format(ref);
 const display=new Intl.DateTimeFormat('de',{day:'numeric',year:'numeric',month:'long',timeZone:'UTC'}).format(ref);
 assert.ok(out.includes('data-month-link="'+id+'">'+month+'<'));
 assert.ok(out.includes('id="label-'+id+'">'+month+'<'));
 assert.ok(out.includes('datetime="'+day+'">'+display+'<'));
});
test('reject stale inputs, omitted rows, and unsafe placeholder shapes',()=>{
 assert.throws(()=>render(html+' ',data,fixture()),/Stale/);
 assert.throws(()=>render(html,data+' ',fixture()),/Stale/);
 const a=fixture();delete a.entries[Object.keys(a.entries)[0]];
 assert.throws(()=>render(html,data,a),/complete/);
 const b=fixture();b.ui.intro='No date';
 assert.throws(()=>render(html,data,b),/placeholder/);
});
