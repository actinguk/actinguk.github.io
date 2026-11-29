import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {validate} from './editorial-guard.mjs';
const day=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/London',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date()),base='https://actinguk.com',sections=['news','london-fringe-theatre'];
const read=p=>fs.readFileSync(p,'utf8'),write=(p,s)=>fs.writeFileSync(p,s),json=p=>JSON.parse(read(p)),save=(p,x)=>write(p,JSON.stringify(x,null,2)+'\n');
const e=x=>String(x??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const url=x=>{try{const u=new URL(x);return u.protocol==='https:'&&!u.username&&!u.password}catch{return false}};
const visible=d=>{const n=Number(d.slice(8)),suffix=n%100>=11&&n%100<=13?'th':({1:'st',2:'nd',3:'rd'}[n%10]||'th');return n+suffix+' '+new Intl.DateTimeFormat('en-GB',{timeZone:'UTC',month:'long',year:'numeric'}).format(new Date(d+'T12:00:00Z'))};
function candidate(x){
 if(!x||!sections.includes(x.section)||!(/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(x.slug||''))||x.slug.length>120||['index','automation-probe'].includes(x.slug))throw Error('Invalid section or slug');
 for(const k of ['title','description','category','subjectKey','developmentKey','source'])if(typeof x[k]!=='string'||!x[k].trim())throw Error('Missing '+k);
 if(x.title.length>180||x.description.length>350||!url(x.source)||!Array.isArray(x.paragraphs)||x.paragraphs.length<2||x.paragraphs.some(p=>typeof p!=='string'||!p.trim()||p.length>3500))throw Error('Invalid source or text');
 const words=x.paragraphs.join(' ').trim().split(/\s+/).length;if(words<150||words>400)throw Error('Body must be 150–400 words, got '+words);
 if(x.date!==day)throw Error('Only current London day may be published');
 if(x.section!=='news'&&(!x.venue||!x.endDate||!(/^\d{4}-\d{2}-\d{2}$/.test(x.endDate))||x.endDate<day))throw Error('Fringe requires current venue and end date');
 const r={url:'/'+x.section+'/'+x.slug+'.html',date:day,title:x.title,description:x.description,category:x.category,source:x.source,subjectKey:x.subjectKey,developmentKey:x.developmentKey,storyKey:x.subjectKey+'/'+x.developmentKey};
 for(const k of ['venue','startDate','endDate'])if(typeof x[k]==='string'&&x[k])r[k]=x[k];
 const sources=[...new Set([x.source,...(Array.isArray(x.sources)?x.sources:[])])];if(sources.length>8||sources.some(s=>!url(s)))throw Error('Invalid sources');
 let image=null;if(x.image){const i=x.image;if(!['src','alt','credit','source','license'].every(k=>typeof i[k]==='string'&&i[k].trim())||!url(i.src)||!url(i.source)||!url(i.license)||!Number.isInteger(i.width)||!Number.isInteger(i.height)||i.width<1||i.height<1)throw Error('Invalid image rights metadata');image={src:i.src,alt:i.alt,credit:i.credit,source:i.source,license:i.license,width:i.width,height:i.height,kind:'contextual photograph'};r.image=image}
 return {r,paragraphs:x.paragraphs,sources,image,section:x.section};
}
function card(a,home){const r=a.r,i=a.image;return '<a class="'+(home?'news-card':'tile')+'" href="'+r.url+'">'+(i?'<img class="newsroom-thumb" src="'+e(i.src)+'" alt="'+e(i.alt)+'" width="'+i.width+'" height="'+i.height+'" loading="lazy" decoding="async"><span class="newsroom-credit">'+e(i.credit)+'</span>':'')+'<span class="eyebrow">'+e(r.category)+' · '+visible(r.date)+'</span><'+(home?'h3':'strong')+'>'+e(r.title)+'</'+(home?'h3':'strong')+'><p>'+e(r.description)+'</p><span'+(home?' class="out"':'')+'>Read article</span></a>'}
function page(a,template){const {r,image,section,paragraphs,sources}=a,fringe=section!=='news',label=fringe?'London fringe':'Industry news',feed=fringe?'fringe-rss.xml':'industry-rss.xml';
 const ld={'@context':'https://schema.org','@type':fringe?'Article':'NewsArticle',headline:r.title,description:r.description,url:base+r.url,datePublished:r.date,dateModified:r.date,inLanguage:'en-GB',author:{'@type':'Organization',name:'Acting UK'},publisher:{'@type':'Organization',name:'Acting UK'},...(image?{image:[image.src]}:{})};
 const header=template.match(/<header\b[\s\S]*?<\/header>/i)?.[0],footer=template.match(/<footer\b[\s\S]*?<\/footer>/i)?.[0];if(!header||!footer)throw Error('Current article template lacks header/footer');
 const html='<!doctype html>\n<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(r.title)+' | Acting UK</title><meta name="description" content="'+e(r.description)+'"><link rel="canonical" href="'+base+r.url+'"><meta name="robots" content="index,follow,max-image-preview:large"><meta property="og:type" content="article"><meta property="og:title" content="'+e(r.title)+'"><meta property="og:description" content="'+e(r.description)+'"><meta property="og:url" content="'+base+r.url+'">'+(image?'<meta property="og:image" content="'+e(image.src)+'"><meta property="og:image:alt" content="'+e(image.alt)+'">':'')+'<meta name="twitter:card" content="'+(image?'summary_large_image':'summary')+'"><link rel="stylesheet" href="/assets/article.css"><link rel="stylesheet" href="/assets/newsroom-images.css"><link rel="alternate" type="application/rss+xml" href="/'+feed+'"><link rel="icon" type="image/png" sizes="96x96" href="/favicon-96.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest"><script type="application/ld+json">'+JSON.stringify(ld).replace(/</g,'\\u003c')+'</script></head><body><a class="skip" href="#main">Skip to content</a>'+header+'<main class="wrap" id="main"><nav class="crumb" aria-label="Breadcrumb"><a href="/">Home</a> › <a href="/'+section+'/">'+label+'</a> › <span aria-current="page">'+e(r.title)+'</span></nav><article><div class="hero"><span class="eyebrow">'+label+' / '+e(r.category)+'</span><h1>'+e(r.title)+'</h1><p class="lead">'+e(r.description)+'</p><div class="meta"><span>Acting UK editorial</span><time datetime="'+r.date+'">'+visible(r.date)+'</time></div></div>'+(image?'<figure class="newsroom-figure"><img class="newsroom-lead" src="'+e(image.src)+'" alt="'+e(image.alt)+'" width="'+image.width+'" height="'+image.height+'" loading="eager" decoding="async"><figcaption>'+e(image.credit)+' · <a href="'+e(image.source)+'" target="_blank" rel="noopener noreferrer">Image source</a> · <a href="'+e(image.license)+'" target="_blank" rel="noopener noreferrer">Licence</a></figcaption></figure>':'')+'<div class="layout"><div class="content">'+paragraphs.map(p=>'<p>'+e(p)+'</p>').join('')+'<div class="sources"><h2>Sources and further information</h2>'+sources.map((s,j)=>'<p><a href="'+e(s)+'" target="_blank" rel="noopener noreferrer">'+(j?'Further information':'Primary source')+'</a></p>').join('')+'</div></div></div></article></main>'+footer+'<script src="/assets/article-audio.js" defer></script><script src="/assets/analytics.js" defer></script></body></html>';
 const format=s=>execFileSync(process.execPath,['scripts/format_articles.mjs','--stdin'],{input:s,encoding:'utf8',maxBuffer:1024*1024});const result=format(html);if(format(result)!==result)throw Error('Formatting not idempotent');return result;
}
function insert(s,marker,add){if(s.split(marker).length!==2)throw Error('Expected unique insertion marker '+marker);return s.replace(marker,marker+'\n'+add+'\n')}
const inbox=process.argv[2];if(!inbox)throw Error('Usage: node scripts/publish-inbox.mjs <inbox-directory>');
const index=json('news/editorial-index.json'),registry=json('content/story-registry.json');const baseline=validate(index,registry);if(baseline.length)throw Error('Existing editorial state invalid: '+baseline.join('; '));
const counts=Object.fromEntries(sections.map(s=>[s,index.articles.filter(a=>a.date===day&&a.url.startsWith('/'+s+'/')).length]));
if(Object.values(counts).some(n=>n>3))throw Error('Existing quota exceeded; refusing additional writes');
if(Object.values(counts).every(n=>n===3)){console.log('Quota already complete',counts);process.exit(0)}
const directory=path.join(inbox,day);if(!fs.existsSync(directory)){console.log('No editorial input for',day,counts);process.exit(0)}
const accepted=[];for(const name of fs.readdirSync(directory).filter(n=>/^[a-z0-9-]+\.json$/.test(n)).sort()){
 let batch;try{const p=path.join(directory,name);if(fs.lstatSync(p).isSymbolicLink()||fs.statSync(p).size>128000)throw Error('Invalid submission file');batch=json(p);if(!Array.isArray(batch)||batch.length>12)throw Error('Expected array of at most 12 articles')}catch(err){console.error('REJECT',name,err.message);continue}
 for(const draft of batch){try{const a=candidate(draft);if(counts[a.section]>=3)continue;if(index.articles.some(r=>r.url===a.r.url)){console.log('Already published',a.r.url);continue}
 if(fs.existsSync(a.r.url.slice(1)))throw Error('Article path already exists');const problems=validate(index,registry,{preflight:true,candidates:[...accepted.map(x=>x.r),a.r]});if(problems.length)throw Error(problems.join('; '));accepted.push(a);counts[a.section]++;
 }catch(err){console.error('REJECT',name,err.message)}}
}
if(!accepted.length){console.log('No qualifying new stories',counts);process.exit(0)}
const templateRow=[...index.articles].reverse().find(r=>r.url.startsWith('/news/')&&fs.existsSync(r.url.slice(1)));if(!templateRow)throw Error('No current article template');const template=read(templateRow.url.slice(1));
const output=new Map();let home=read('index.html').replace(/(Editor’s briefing \/ )[^<]+/,'$1'+visible(day));
for(const a of accepted)output.set(a.r.url.slice(1),page(a,template));
for(const [s,margin] of [['news',30],['london-fringe-theatre',24]]){const group=accepted.filter(a=>a.section===s);if(!group.length)continue;const p=s+'/index.html';output.set(p,insert(read(p),'<!-- newsroom:articles:start -->',group.map(a=>card(a,false)).join('\n')));home=insert(home,'<div class="news-grid" style="margin-bottom:'+margin+'px">',group.map(a=>card(a,true)).join('\n'))}
output.set('index.html',home);
const sitemap=read('sitemap.xml');if(!sitemap.includes('</urlset>'))throw Error('Missing sitemap marker');output.set('sitemap.xml',sitemap.replace('</urlset>',accepted.map(({r})=>'<url><loc>'+base+r.url+'</loc><lastmod>'+day+'</lastmod></url>').join('\n')+'\n</urlset>'));
const rss=read('rss.xml'),pub=new Date().toUTCString();const items=accepted.map(({r})=>'<item><title>'+e(r.title)+'</title><link>'+base+r.url+'</link><guid isPermaLink="true">'+base+r.url+'</guid><description>'+e(r.description)+'</description><pubDate>'+pub+'</pubDate></item>').join('\n');if(!rss.includes('<item>'))throw Error('RSS missing item marker');output.set('rss.xml',rss.replace('<item>',items+'\n<item>'));
for(const [p,s] of output)write(p,s);
index.articles.push(...accepted.map(a=>a.r));save('news/editorial-index.json',index);
execFileSync(process.execPath,['scripts/editorial-guard.mjs','--sync'],{stdio:'inherit'});
execFileSync(process.execPath,['scripts/editorial-guard.mjs','--check'],{stdio:'inherit'});
execFileSync(process.execPath,['scripts/generate-discovery.mjs'],{stdio:'inherit',env:{...process.env,ACTINGUK_DAY:day}});
for(const a of accepted)console.log('READY',a.r.url);
console.log('Quota after transaction',counts);
