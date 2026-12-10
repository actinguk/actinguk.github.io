import assert from 'node:assert/strict';
import {test} from 'node:test';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {reserveToDraft,readReserve} from './editorial-reserve.mjs';
const verifiedOn='2031-01-10',day='2031-01-11';
const production=(section,id,extra={})=>({section,slug:'fixture-reserve-'+id,title:'Headline'+id.replaceAll('-',''),description:'Description'+id.replaceAll('-',''),category:'Industry policy',subjectKey:'fixture:reserve-'+id,developmentKey:'first',source:'https://example.org/reserve/'+id,paragraphs:[Array(80).fill('Fixture editorial words').join(' ').slice(0,750),Array(80).fill('Second fixture paragraph').join(' ').slice(0,750)],...(section==='news'?{}:{endDate:'2031-01-14',venue:'Fixture theatre'}),verifiedOn,publishFrom:day,expiresOn:'2031-01-13',...extra});
const json=(p,x)=>fs.writeFileSync(p,JSON.stringify(x));
test('strict validity windows; no re-dating or casting fallback',()=>{
 const item=production('news','check');
 assert.equal(reserveToDraft(item,verifiedOn,day).date,day);
 assert.equal(reserveToDraft(item,verifiedOn,'2031-01-13').date,'2031-01-13');
 assert.equal(reserveToDraft(item,verifiedOn,'2031-01-14'),null);
 assert.equal(reserveToDraft(item,verifiedOn,'2031-01-10'),null);
 for(const invalid of [{date:day},{publishFrom:'2031-02-30'},{expiresOn:'2031-01-30'},{deadline:day},{applicationUrl:'https://example.org'}, {category:'Open auditions'}]){
  assert.throws(()=>reserveToDraft({...item,...invalid},verifiedOn,day));
 }
 assert.throws(()=>reserveToDraft(item,'2031-01-09',day));
 assert.throws(()=>reserveToDraft(production('london-fringe-theatre','bad',{endDate:'2031-01-12'}),verifiedOn,day));
});
test('missing inbox automatically fills one real rendered edition from reserve without duplicates',t=>{
 const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'actinguk-reserve-'));
 t.after(()=>fs.rmSync(tmp,{recursive:true,force:true}));
 for(const name of ['scripts','news','content','london-fringe-theatre','casting-opportunities','follow','index.html','sitemap.xml','rss.xml','news-sitemap.xml','industry-rss.xml','fringe-rss.xml']){
  if(fs.existsSync(name))fs.cpSync(name,path.join(tmp,name),{recursive:true});
 }
 const r=path.join(tmp,'reserve'), folder=path.join(r,verifiedOn);
 fs.mkdirSync(folder,{recursive:true});
 const seed=production('news','a');
 const earlier={...seed,slug:'fixture-expired',expiresOn:'2031-01-10',publishFrom:'2031-01-10'};
 const later={...seed,slug:'fixture-not-yet',publishFrom:'2031-01-12'};
 const indexFile=path.join(tmp,'news/editorial-index.json');
 const registry=JSON.parse(fs.readFileSync(path.join(tmp,'content/story-registry.json'),'utf8'));
 const used=registry.stories.find(s=>s.source&&s.subjectKey&&s.developmentKey);
 const dup=production('news','retitled',{subjectKey:used.subjectKey,developmentKey:used.developmentKey,source:used.source});
 const quota=JSON.parse(fs.readFileSync('scripts/editorial-quota.json','utf8'));
 const cohort=[earlier,later,dup,...Object.entries(quota).flatMap(([s,max])=>Array.from({length:max+1},(_,i)=>production(s,(s==='news'?'industry':'fringe')+'-'+i)))];
 json(path.join(folder,'fixture-a.json'),cohort.slice(0,10));
 json(path.join(folder,'fixture-b.json'),cohort.slice(10));
 assert.equal(readReserve(r,day).length,cohort.length-2);
 fs.writeFileSync(path.join(tmp,'freeze.mjs'),"const RealDate=globalThis.Date; globalThis.Date=class extends RealDate{constructor(...a){super(...(a.length?a:['2031-01-11T11:00:00Z']));}};\n");
 const run=()=>execFileSync(process.execPath,['--import','./freeze.mjs','scripts/publish-inbox.mjs',path.join(tmp,'no-inbox'),'--reserve',r],{cwd:tmp,encoding:'utf8',stdio:['ignore','pipe','pipe']});
 assert.match(run(),/RESERVE ACCEPTED/);
 const rows=JSON.parse(fs.readFileSync(indexFile,'utf8')).articles.filter(x=>x.date===day);
 for(const [s,max] of Object.entries(quota))assert.equal(rows.filter(x=>x.url.startsWith('/'+s+'/')).length,max);
 assert.ok(rows.every(x=>!/(expired|not-yet|retitled)/.test(x.url)));
 assert.ok(rows.every(x=>fs.existsSync(path.join(tmp,x.url.slice(1)))));
 const last=rows.filter(x=>x.url.startsWith('/news/')).at(-1).url;
 assert.match(fs.readFileSync(path.join(tmp,'index.html'),'utf8'),new RegExp('call-sheet-lead[^]+?'+last));
 assert.match(run(),/Quota already complete/);
});
