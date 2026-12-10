/**
 * Locale adapter for the existing Acting UK calendar index. This builds the
 * page with the original index HTML and structured English event source,
 * replacing only copy, rendered dates, and filter aria-live strings.
 * Routing/hreflang and analytics are the site's separate release layers.
 */
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
export const CALENDAR_ROUTE='/guides/actor-calendar/';
export const TYPES=['apply','festival','industry','career','extras'];
export const LOCALES=['de','fr','es','ko','zh-CN','ja','it','uk'];
const SOURCE_KEYS=['title','summary'];
const e=(x)=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
const raw=(x)=>String(x).replaceAll('&amp;','&').replaceAll('&lt;','<').replaceAll('&gt;','>').replaceAll('&quot;','"').replaceAll('&#39;',"'");
const digest=(x)=>createHash('sha256').update(x).digest('hex');
const date=s=>new Date(s+'T12:00:00Z');
const month=(s,l)=>new Intl.DateTimeFormat(l,{year:'numeric',month:'long',timeZone:'UTC'}).format(date(s));
const fullDate=(s,l)=>new Intl.DateTimeFormat(l,{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'}).format(date(s));
const time=(s,l)=>new Intl.DateTimeFormat(l,{hour:'numeric',minute:'2-digit',hourCycle:'h23',timeZone:'UTC'}).format(new Date('2000-01-01T'+s+':00Z'));
const plain=(x,path)=>{
 if(typeof x!=='string'||!x.trim()||x.length>5000||/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/.test(x))throw Error('Invalid/missing localized string: '+path);
 return x;
};
const staticMap={
 eyebrow:'The Actor’s Paper / Dates that matter', headline:'The UK Actor Calendar', lead:'When to apply, when to show up, and what each date means for your working life.',
 skip:'Skip to content', mainNavigation:'Main navigation', industryNav:'Industry news', castingNav:'Casting opportunities', fringeNav:'London Fringe', breadcrumb:'Breadcrumb', home:'Home', crumbCalendar:'Actor calendar',
 download:'Download calendar (.ics)', spotlight:'When to apply to Spotlight', yearGuide:'Read the 2027 actor’s year guide', extrasGuide:'Find paid film and TV extra work', headshots:'When to update your headshots',
 jumpMonth:'Jump to a month', show:'Show', all:'All categories', past:'Include past dates',
 watch:'Dates to watch', graduate:'Spotlight Graduate membership:', festivals:'London Film Festival, Greater Manchester Fringe and Belfast International Arts Festival:',
 verified:'See current verified casting opportunities', policy:'Editorial policy', contact:'Contact', follow:'Follow'
};
export const EN_UI={
 ...staticMap,
 title:'UK Actor Calendar',
 description:'UK actors’ dates for applications, festival registration, industry events and freelance deadlines. Each date has a short briefing and official sources.',
 intro:'Start with applications if you’re looking for work or developing a show. Festival dates are for planning, not auditions. Dates for paid extras describe filming availability, not cutoffs. Dates checked {0}. Times are UK local time.',
 graduateBody:'The official guidance describes a January cutoff but no exact day is confirmed in this calendar. Ask your course lead for the current intake deadline; the standard Performer route is separate.',
 festivalBody:'Check for full 2027 dates and application windows on {0}, {1} and {2}. We don’t roll old dates forward.',
 timeLocal:'{0} UK time',
 through:'Through {0}',
 type_apply:'Applications & deadlines',type_festival:'Festivals',type_industry:'Industry dates',type_career:'Career admin',type_extras:'Paid extras · filming dates',
 count_one:'{count} entry',count_other:'{count} entries',count_empty:'No matching upcoming dates. Try another category or include past dates.'
};
function readInput(source){
 const input=JSON.parse(source);
 if(!Array.isArray(input.entries)||!input.entries.length||!/^\d{4}-\d{2}-\d{2}$/.test(input.checked))throw Error('Invalid English calendar data');
 const ids=new Set();
 for(const r of input.entries){
  if(!/^[a-z0-9-]+$/.test(r.id)||ids.has(r.id)||!/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(r.date)||!TYPES.includes(r.type)||!r.title||!r.summary)throw Error('Invalid English calendar entry: '+r.id);
  ids.add(r.id);
 }
 return input;
}
export function extract(html,data){
 const src=readInput(data);
 return {format:1,route:CALENDAR_ROUTE,sourceSha256:{html:digest(html),data:digest(data)},ui:{...EN_UI},entries:Object.fromEntries(src.entries.map(({id,...r})=>[id,Object.fromEntries(SOURCE_KEYS.map(k=>[k,r[k]]))]))};
}
function pattern(s, inserts, key){
 const found=[...s.matchAll(/\{(\d+)\}/g)].map(m=>Number(m[1]));
 if(found.length!==inserts.length||new Set(found).size!==inserts.length||found.some(n=>n>=inserts.length))throw Error('Invalid placeholders: '+key);
 return e(s).replace(/\{(\d+)\}/g,(_,i)=>inserts[Number(i)]);
}
function replaceOne(html,re,fn,label){
 let n=0;const result=html.replace(re,(...m)=>{n++;return fn(...m);});
 if(n!==1)throw Error('Expected one source '+label+', saw '+n);
 return result;
}
export function render(html,data,pack){
 const src=readInput(data), expected=extract(html,data);
 const locale=pack?.locale==='zh-cn'?'zh-CN':pack?.locale;
 if(!LOCALES.includes(locale)||pack?.format!==1)throw Error('Unsupported locale/format');
 if(pack.route!==CALENDAR_ROUTE||pack.sourceSha256?.html!==expected.sourceSha256.html||pack.sourceSha256?.data!==expected.sourceSha256.data)throw Error('Stale or wrong calendar translation pack');
 for(const k of Object.keys(EN_UI))plain(pack.ui?.[k],'ui.'+k);
 for(const k of Object.keys(pack.ui))if(!(k in EN_UI)&&!/^count_(zero|two|few|many)$/.test(k))throw Error('Unknown UI key: '+k);
 for(const k of Object.keys(pack.ui).filter(k=>/^count_(zero|one|two|few|many|other)$/.test(k))){
  plain(pack.ui[k],'ui.'+k);
  if((pack.ui[k].match(/\{count\}/g)||[]).length!==1)throw Error('Invalid count format '+k);
 }
 const ids=src.entries.map(r=>r.id);
 if(!pack.entries||Object.keys(pack.entries).length!==ids.length||ids.some(id=>!Object.hasOwn(pack.entries,id)))throw Error('Require complete translated calendar rows');
 for(const id of ids){
  if(Object.keys(pack.entries[id]).sort().join()!==[...SOURCE_KEYS].sort().join())throw Error('Unexpected entry fields '+id);
  for(const k of SOURCE_KEYS)plain(pack.entries[id][k],id+'.'+k);
 }
 const t=k=>e(pack.ui[k]);
 const byId=Object.fromEntries(src.entries.map(r=>[r.id,r]));
 const matched=new Set();
 let out=replaceOne(html,/<html lang="en-GB">/g,()=>'<html lang="'+locale+'">','document lang');
 out=replaceOne(out,/<title>[^<]*<\/title>/g,()=>'<title>'+t('title')+' | Acting UK</title>','page title');
 for(const [key,field] of [['name="description"','description'],['property="og:title"','title'],['property="og:description"','description']]){
  out=replaceOne(out,new RegExp('<meta '+key+' content="[^"]*">','g'),()=>'<meta '+key+' content="'+t(field)+'">',key);
 }
 out=replaceOne(out,/<script type="application\/ld\+json">(.*?)<\/script>/gs,(_,s)=>{
  const m=JSON.parse(s);m.name=pack.ui.title;m.inLanguage=locale;
  m.url='https://actinguk.com/'+locale.toLowerCase()+CALENDAR_ROUTE;
  return '<script type="application/ld+json">'+JSON.stringify(m).replace(/</g,'\\u003c')+'</script>';
 },'structured metadata');
 // Only literal, known template phrases are eligible for direct replace.
 const pairs=new Map(Object.entries(staticMap).map(([key,value])=>[e(value),t(key)]));
 out=out.replace(/>([^<>]+)</g,(m,s)=>pairs.has(s)?'>'+pairs.get(s)+'<':m);
 out=out.replace(/aria-label="([^"]+)"/g,(m,s)=>pairs.has(s)?'aria-label="'+pairs.get(s)+'"':m);
 out=replaceOne(out,/<label>Show (<select data-calendar-type>)/g,(_,s)=>'<label>'+t('show')+' '+s,'filter label');
 out=replaceOne(out,/<input type="checkbox" data-calendar-past> Include past dates/g,()=>'<input type="checkbox" data-calendar-past> '+t('past'),'include past checkbox');
 for(const type of TYPES){
  out=replaceOne(out,new RegExp('<option value="'+type+'">[^<]*</option>','g'),()=>'<option value="'+type+'">'+t('type_'+type)+'</option>','category option '+type);
 }
 for(const p of ['one','other','empty','zero','two','few','many']){
  if(pack.ui['count_'+p])out=replaceOne(out,/<div class="calendar-filters"(.*?) hidden>/g,(_,a)=>'<div class="calendar-filters"'+a+' data-status-'+p+'="'+t('count_'+p)+'" hidden>','filter state');
 }
 const timeTag=s=>'<time datetime="'+s+'">'+e(fullDate(s,locale))+'</time>';
 out=replaceOne(out,/<p class="calendar-intro">.*?<\/p>/gs,()=>'<p class="calendar-intro">'+pattern(pack.ui.intro,[timeTag(src.checked)],'intro')+'</p>','calendar intro');
 const row=/<li class="calendar-event" data-type="([^"]+)" data-until="([^"]+)"><div class="calendar-date"><time datetime="([^"]+)">[^<]*<\/time><\/div><div><p class="calendar-badge">.*?<\/p><h3><a href="([^"]+)">([^<]*)<\/a><\/h3><p>([^<]*)<\/p><\/div><\/li>/gs;
 out=out.replace(row,(_,type,until,day,href,oldTitle,oldSummary)=>{
  const id=href.split('#')[1],r=byId[id],tr=pack.entries[id];
  if(!r||matched.has(id)||r.type!==type||r.date!==day||(r.end||r.date)!==until||r.title!==raw(oldTitle)||r.summary!==raw(oldSummary))throw Error('Calendar row drift/source mismatch: '+id);
  matched.add(id);
  const when=r.end?pattern(pack.ui.through,[timeTag(r.end)],'through'):r.time?pattern(pack.ui.timeLocal,[e(time(r.time,locale))],'timeLocal'):'';
  return '<li class="calendar-event" data-type="'+type+'" data-until="'+until+'"><div class="calendar-date">'+timeTag(day)+'</div><div><p class="calendar-badge">'+t('type_'+type)+(when?' · '+when:'')+'</p><h3><a href="'+href+'">'+e(tr.title)+'</a></h3><p>'+e(tr.summary)+'</p></div></li>';
 });
 if(matched.size!==ids.length)throw Error('Calendar index row inventory mismatch; '+matched.size+' of '+ids.length);
 out=out.replace(/((?:data-month-link|id="label[^"]*?)="?)([0-9]{4}-[0-9]{2})(">)[^<]*(<\/(?:a|h2)>)/g,(m,a,key,b,c)=>a+key+b+e(month(key+'-01',locale))+c);
 // The month h2 id format has a fixed prefix and no localized identity.
 out=out.replace(/(<h2 id="label-)([0-9]{4}-[0-9]{2})(">)[^<]*(<\/h2>)/g,(_,a,key,b,c)=>a+key+b+e(month(key+'-01',locale))+c);
 out=replaceOne(out,/(<aside class="calendar-watch"><h2>[^<]*<\/h2><p><strong>[^<]*<\/strong>) [^<]*(<\/p>)/g,(_,a,b)=>a+' '+t('graduateBody')+b,'graduate watch note');
 out=replaceOne(out,/(<p><strong>[^<]*<\/strong>)[^<]*(<a [^>]*>[^<]*<\/a>)[^<]*(<a [^>]*>[^<]*<\/a>)[^<]*(<a [^>]*>[^<]*<\/a>)[^<]*(<\/p>)/g,(_,a,x,y,z,b)=>a+' '+pattern(pack.ui.festivalBody,[x,y,z],'festivalBody')+b,'festival watch note');
 out=out.replace('/assets/actor-calendar.js?v=1','/assets/actor-calendar-locale.js?v=1');
 return out;
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const [action,htmlPath,dataPath,packPath,output]=process.argv.slice(2),html=readFileSync(htmlPath,'utf8'),data=readFileSync(dataPath,'utf8');
 if(action==='extract')process.stdout.write(JSON.stringify(extract(html,data),null,2)+'\n');
 else if(action==='render'){const result=render(html,data,JSON.parse(readFileSync(packPath,'utf8')));if(output)writeFileSync(output,result);else process.stdout.write(result);}
 else throw Error('Use extract HTML DATA or render HTML DATA PACK [OUTPUT]');
}
