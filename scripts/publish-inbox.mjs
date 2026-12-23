import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {validate} from './editorial-guard.mjs';
import {ordinalDateLabel as visible} from './editorial-date-labels.mjs';
import {renderHomeEdition} from './render-home-edition.mjs';
import {archiveCard} from './archive-card.mjs';
import {readReserve} from './editorial-reserve.mjs';
const day=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/London',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date()),base='https://actinguk.com',sections=['news','london-fringe-theatre'];
const read=p=>fs.readFileSync(p,'utf8'),write=(p,s)=>fs.writeFileSync(p,s),json=p=>JSON.parse(read(p)),save=(p,x)=>write(p,JSON.stringify(x,null,2)+'\n');
const quota=json('scripts/editorial-quota.json');
if(sections.some(s=>!Number.isInteger(quota[s])||quota[s]<1))throw Error('Invalid editorial quota');
const e=x=>String(x??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const url=x=>{try{const u=new URL(x);return u.protocol==='https:'&&!u.username&&!u.password}catch{return false}};
function originalIllustration(r,section){
 const fringe=section!=='news';
 const palette=Array.from(r.url).reduce((n,c)=>(Math.imul(n,31)+c.charCodeAt(0))>>>0,0)%3;
 const [bg,light,accent]=[['#17233b','#ffd385','#df7865'],['#271c35','#ffe0ae','#ca9cda'],['#162829','#f5dc9d','#81c5b4']][palette];
 const label=fringe?'London fringe':'Industry news';
 const filename=r.url.replace(/\.html$/,'-illustration.svg');
 const motif=fringe
  ? '<path d="M0 0h360L210 520 0 670zM1200 0H840l150 520 210 150z" fill="'+accent+'" opacity=".45"/><path d="M550 30h100l330 460H220z" fill="'+light+'" opacity=".24"/><ellipse cx="600" cy="490" rx="375" ry="89" fill="'+light+'" opacity=".74"/><path d="M505 480v-69h190v69" fill="none" stroke="'+bg+'" stroke-width="18"/><path d="M530 480v38m140-38v38" stroke="'+bg+'" stroke-width="16"/>'
  : '<rect x="327" y="278" width="546" height="235" rx="20" fill="'+accent+'"/><path d="M327 282l-31-86 527-155 29 86z" fill="'+light+'"/><path d="M382 259l40-100m100 59 40-100m100 59 40-100m100 59 37-92" stroke="'+bg+'" stroke-width="23"/><path d="M420 380h360m-360 49h240" stroke="'+bg+'" stroke-width="14" opacity=".55"/>';
 const svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 675" width="1200" height="675" role="img"><title>'+label+' editorial illustration</title><rect width="1200" height="675" fill="'+bg+'"/>'+motif+'<text x="50" y="620" fill="'+light+'" font-family="sans-serif" font-size="31" letter-spacing="3">ACTING UK / '+label.toUpperCase()+'</text></svg>\n';
 return {path:filename.slice(1),svg,image:{src:base+filename,alt:fringe?'Editorial illustration of an empty stage under a spotlight':'Editorial illustration of a film clapperboard',credit:'Original editorial illustration: Acting UK',source:base+r.url,width:1200,height:675,kind:'editorial illustration'}};
}
function candidate(x){
 if(!x||!sections.includes(x.section)||!(/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(x.slug||''))||x.slug.length>120||['index','automation-probe'].includes(x.slug))throw Error('Invalid section or slug');
 for(const k of ['title','description','category','subjectKey','developmentKey','source'])if(typeof x[k]!=='string'||!x[k].trim())throw Error('Missing '+k);
 if(x.title.length>180||x.description.length>350||!url(x.source)||!Array.isArray(x.paragraphs)||x.paragraphs.length<2||x.paragraphs.some(p=>typeof p!=='string'||!p.trim()||p.length>3500))throw Error('Invalid source or text');
 const words=x.paragraphs.join(' ').trim().split(/\s+/).length;if(words<150||words>400)throw Error('Body must be 150–400 words, got '+words);
 if(x.date!==day)throw Error('Only current London day may be published');
 if(x.section!=='news'&&(!x.venue||!x.endDate||!(/^\d{4}-\d{2}-\d{2}$/.test(x.endDate))||x.endDate<day))throw Error('Fringe requires current venue and end date');
 const [title,description,...paragraphs]=JSON.parse(execFileSync('python3',['scripts/editorial_dates.py','--stdin-json'],{input:JSON.stringify([x.title,x.description,...x.paragraphs]),encoding:'utf8'}));
 const r={url:'/'+x.section+'/'+x.slug+'.html',date:day,title,description,category:x.category,source:x.source,subjectKey:x.subjectKey,developmentKey:x.developmentKey,storyKey:x.subjectKey+'/'+x.developmentKey};
 for(const k of ['venue','startDate','endDate'])if(typeof x[k]==='string'&&x[k])r[k]=x[k];
 if(x.deadline!==undefined||x.applicationUrl!==undefined){
   const stamp=typeof x.deadline==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(x.deadline)?Date.parse(x.deadline+'T12:00:00Z'):NaN;
   if(x.section!=='news'||!x.category.toLowerCase().includes('casting')||!Number.isFinite(stamp)||new Date(stamp).toISOString().slice(0,10)!==x.deadline||x.deadline<day||!url(x.applicationUrl))throw Error('Open calls need a verified official HTTPS application URL and a current deadline');
   r.deadline=x.deadline;r.applicationUrl=x.applicationUrl;
 }
 for(const k of ['actorTakeaway','fringePickNote']){
   if(typeof x[k]!=='string'||!x[k].trim()||x[k].trim().length>320)continue;
   if(k==='fringePickNote'&&x.section==='news')continue;
   r[k]=JSON.parse(execFileSync('python3',['scripts/editorial_dates.py','--stdin-json'],{input:JSON.stringify([x[k].trim()]),encoding:'utf8'}))[0];
 }
 const sources=[...new Set([x.source,...(Array.isArray(x.sources)?x.sources:[])])];if(sources.length>8||sources.some(s=>!url(s)))throw Error('Invalid sources');
 let image=null;if(x.image){const i=x.image;if(!['src','alt','credit','source','license'].every(k=>typeof i[k]==='string'&&i[k].trim())||!url(i.src)||!url(i.source)||!url(i.license)||!Number.isInteger(i.width)||!Number.isInteger(i.height)||i.width<1||i.height<1)throw Error('Invalid image rights metadata');image={src:i.src,alt:i.alt,credit:i.credit,source:i.source,license:i.license,width:i.width,height:i.height,kind:'contextual photograph'};}
 const illustration=image?null:originalIllustration(r,x.section);
 image=image??illustration.image;r.image=image;
 return {r,paragraphs,sources,image,illustration,section:x.section};
}
function page(a,template){const {r,image,section,paragraphs,sources}=a,fringe=section!=='news',label=fringe?'London fringe':'Industry news',feed=fringe?'fringe-rss.xml':'industry-rss.xml';
 const ld={'@context':'https://schema.org','@type':fringe?'Article':'NewsArticle',headline:r.title,description:r.description,url:base+r.url,datePublished:r.date,dateModified:r.date,inLanguage:'en-GB',author:{'@type':'Organization',name:'Acting UK'},publisher:{'@type':'Organization',name:'Acting UK'},...(image?{image:[image.src]}:{})};
 const header=template.match(/<header\b[\s\S]*?<\/header>/i)?.[0],footer=template.match(/<footer\b[\s\S]*?<\/footer>/i)?.[0];if(!header||!footer)throw Error('Current article template lacks header/footer');
 const html='<!doctype html>\n<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(r.title)+' | Acting UK</title><meta name="description" content="'+e(r.description)+'"><link rel="canonical" href="'+base+r.url+'"><meta name="robots" content="index,follow,max-image-preview:large"><meta property="og:type" content="article"><meta property="og:title" content="'+e(r.title)+'"><meta property="og:description" content="'+e(r.description)+'"><meta property="og:url" content="'+base+r.url+'">'+(image?'<meta property="og:image" content="'+e(image.src)+'"><meta property="og:image:alt" content="'+e(image.alt)+'">':'')+'<meta name="twitter:card" content="'+(image?'summary_large_image':'summary')+'"><link rel="stylesheet" href="/assets/article.css"><link rel="stylesheet" href="/assets/newsroom-images.css"><link rel="alternate" type="application/rss+xml" href="/'+feed+'"><link rel="icon" type="image/png" sizes="96x96" href="/favicon-96.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest"><script type="application/ld+json">'+JSON.stringify(ld).replace(/</g,'\\u003c')+'</script></head><body><a class="skip" href="#main">Skip to content</a>'+header+'<main class="wrap" id="main"><nav class="crumb" aria-label="Breadcrumb"><a href="/">Home</a> › <a href="/'+section+'/">'+label+'</a> › <span aria-current="page">'+e(r.title)+'</span></nav><article><div class="hero"><span class="eyebrow">'+label+' / '+e(r.category)+'</span><h1>'+e(r.title)+'</h1><p class="lead">'+e(r.description)+'</p><div class="meta"><span>Acting UK editorial</span><time datetime="'+r.date+'">'+visible(r.date)+'</time></div></div>'+(image?'<figure class="newsroom-figure"><img class="newsroom-lead" src="'+e(image.src)+'" alt="'+e(image.alt)+'" width="'+image.width+'" height="'+image.height+'" loading="eager" decoding="async"><figcaption>'+e(image.credit)+(image.license?' · <a href="'+e(image.source)+'" target="_blank" rel="noopener noreferrer">Image source</a> · <a href="'+e(image.license)+'" target="_blank" rel="noopener noreferrer">Licence</a>':'')+'</figcaption></figure>':'')+'<div class="layout"><div class="content">'+paragraphs.map(p=>'<p>'+e(p)+'</p>').join('')+(r.actorTakeaway?'<aside class="actor-takeaway"><h2>What this means for actors</h2><p>'+e(r.actorTakeaway)+'</p></aside>':'')+'<div class="sources"><h2>Sources and further information</h2>'+sources.map((s,j)=>'<p><a href="'+e(s)+'" target="_blank" rel="noopener noreferrer">'+(j?'Further information':'Primary source')+'</a></p>').join('')+'</div></div></div></article></main>'+footer+'<script src="/assets/article-audio.js" defer></script><script src="/assets/analytics.js" defer></script></body></html>';
 const format=s=>execFileSync(process.execPath,['scripts/format_articles.mjs','--stdin'],{input:s,encoding:'utf8',maxBuffer:1024*1024});const result=format(html);if(format(result)!==result)throw Error('Formatting not idempotent');return result;
}
function insert(s,marker,add){if(s.split(marker).length!==2)throw Error('Expected unique insertion marker '+marker);return s.replace(marker,()=>marker+'\n'+add+'\n')}
const [inbox,flag,reserve,...extra]=process.argv.slice(2);if(!inbox||extra.length||(flag!==undefined&&(flag!=='--reserve'||!reserve)))throw Error('Usage: node scripts/publish-inbox.mjs <inbox-directory> [--reserve <reserve-directory>]');
const index=json('news/editorial-index.json'),registry=json('content/story-registry.json');const baseline=validate(index,registry);if(baseline.length)throw Error('Existing editorial state invalid: '+baseline.join('; '));
const approved=process.env.ACTINGUK_APPROVED_ID;
if(approved && (!/^[a-f0-9-]{36}$/.test(approved)||reserve))throw Error("Invalid approval");
const counts=Object.fromEntries(sections.map(s=>[s,index.articles.filter(a=>a.date===day&&a.editorialSupplement!==true&&!a.url.startsWith(`/${s}/submission-`)&&a.url.startsWith('/'+s+'/')).length]));
if(!approved&&sections.some(s=>counts[s]>quota[s]))throw Error('Existing quota exceeded; refusing additional writes');
if(!approved&&sections.every(s=>counts[s]===quota[s])){console.log('Quota already complete',counts);process.exit(0)}
const directory=path.join(inbox,day),accepted=[];
function consider(draft,label,fromReserve=false){
 try{
  if(!approved&&draft&&sections.includes(draft.section)&&counts[draft.section]>=quota[draft.section])return;
  if(approved && draft.slug!==`submission-${approved}`)throw Error("Approval mismatch");
  const a=candidate(draft);
  if(index.articles.some(r=>r.url===a.r.url)){if(!fromReserve)console.log('Already published',a.r.url);return;}
  if(fs.existsSync(a.r.url.slice(1)))throw Error('Article path already exists');
  const problems=validate(index,registry,{preflight:true,candidates:[...accepted.map(x=>x.r),a.r]});
  if(problems.length)throw Error(problems.join('; '));
  accepted.push(a);counts[a.section]++;
  if(fromReserve)console.log('RESERVE ACCEPTED',label,a.r.url);
 }catch(err){console.error('REJECT',label,err.message);}
}
if(fs.existsSync(directory))for(const name of fs.readdirSync(directory).filter(n=>/^[a-z0-9-]+\.json$/.test(n)).sort()){
 let batch;try{const p=path.join(directory,name);if(!fs.lstatSync(p).isFile()||fs.statSync(p).size>128000)throw Error('Invalid submission file');batch=json(p);if(!Array.isArray(batch)||batch.length>12)throw Error('Expected array of at most 12 articles');}catch(err){console.error('REJECT',name,err.message);continue;}
 for(const draft of batch)consider(draft,name);
}
if(reserve&&sections.some(s=>counts[s]<quota[s])){
 let reserveDrafts=[];
 try{reserveDrafts=readReserve(reserve,day);}catch(err){console.error('RESERVE READ FAILED',err.message);}
 for(const {label,draft} of reserveDrafts){
  consider(draft,label,true);
  if(sections.every(s=>counts[s]===quota[s]))break;
 }
}
if(approved && accepted.length!==1)throw Error('Approved story did not pass editorial validation');
if(!accepted.length){console.log('No qualifying new stories',counts);process.exit(0)}
const templateRow=[...index.articles].reverse().find(r=>r.url.startsWith('/news/')&&fs.existsSync(r.url.slice(1)));if(!templateRow)throw Error('No current article template');const template=read(templateRow.url.slice(1));
const output=new Map();
for(const a of accepted){
 if(a.illustration){if(fs.existsSync(a.illustration.path))throw Error('Illustration path already exists');output.set(a.illustration.path,a.illustration.svg);}
 output.set(a.r.url.slice(1),page(a,template));
}
for(const section of sections){const group=accepted.filter(a=>a.section===section);if(!group.length)continue;const p=section+'/index.html';output.set(p,insert(read(p),'<!-- newsroom:articles:start -->',group.map(archiveCard).join('\n')));}
index.articles.push(...accepted.map(a=>a.r));
output.set('index.html',renderHomeEdition(read('index.html'),index));
const sitemap=read('sitemap.xml');if(!sitemap.includes('</urlset>'))throw Error('Missing sitemap marker');output.set('sitemap.xml',sitemap.replace('</urlset>',accepted.map(({r})=>'<url><loc>'+base+r.url+'</loc><lastmod>'+day+'</lastmod></url>').join('\n')+'\n</urlset>'));
const rss=read('rss.xml'),pub=new Date().toUTCString();const items=accepted.map(({r})=>'<item><title>'+e(r.title)+'</title><link>'+base+r.url+'</link><guid isPermaLink="true">'+base+r.url+'</guid><description>'+e(r.description)+'</description><pubDate>'+pub+'</pubDate></item>').join('\n');if(!rss.includes('<item>'))throw Error('RSS missing item marker');output.set('rss.xml',rss.replace('<item>',()=>items+'\n<item>'));
for(const [p,s] of output)write(p,s);
save('news/editorial-index.json',index);
execFileSync(process.execPath,['scripts/editorial-guard.mjs','--sync'],{stdio:'inherit'});
execFileSync(process.execPath,['scripts/editorial-guard.mjs','--check'],{stdio:'inherit'});
execFileSync(process.execPath,['scripts/generate-discovery.mjs'],{stdio:'inherit',env:{...process.env,ACTINGUK_DAY:day}});
for(const a of accepted)console.log('READY',a.r.url);
console.log('Quota after transaction',counts);
