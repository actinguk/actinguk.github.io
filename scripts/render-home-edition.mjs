import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
import {ordinalDateLabel} from './editorial-date-labels.mjs';

const start='<!-- call-sheet:edition:start -->';
const end='<!-- call-sheet:edition:end -->';
const e=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const isNews=r=>r.url.startsWith('/news/');
const section=r=>isNews(r)?'Industry news':'London fringe';
const label=r=>e(section(r))+(r.category?' / '+e(r.category):'');
const isStory=r=>r&&/^\d{4}-\d{2}-\d{2}$/.test(r.date)&&
  /^\/(?:news|london-fringe-theatre)\/[a-z0-9-]+\.html$/.test(r.url)&&r.url!=='/news/automation-probe.html'&&r.title;
const credit=i=>i?.credit?'<figcaption>'+e(i.credit)+'</figcaption>':'';
function leadImage(i){
  if(!i?.src||!/^https:\/\//.test(i.src)||!i.width||!i.height||!i.alt||!i.credit)return '';
  return '<figure class="call-sheet-image"><img src="'+e(i.src)+'" alt="'+e(i.alt)+'" width="'+Number(i.width)+'" height="'+Number(i.height)+'" fetchpriority="high" decoding="async">'+credit(i)+'</figure>';
}
const item=(r,short=false)=>'<li><span class="call-sheet-label">'+label(r)+'</span>'+
  '<'+(short?'h4':'h3')+'><a href="'+e(r.url)+'">'+e(r.title)+'</a></'+(short?'h4':'h3')+'>'+
  (!short&&r.description?'<p>'+e(r.description)+'</p>':'')+'</li>';
export function renderHomeEdition(html,index){
  if(html.split(start).length!==2||html.split(end).length!==2||html.indexOf(start)>=html.indexOf(end))throw Error('Homepage edition markers are missing or duplicated');
  const rows=index.articles.filter(isStory);
  const date=rows.map(r=>r.date).sort().at(-1);
  const edition=rows.filter(r=>r.date===date);
  // The publisher appends accepted stories. For the same publication date,
  // the last Industry News entry is the most recently published.
  const lead=rows.reduce((latest,story)=>
    isNews(story)&&(!latest||story.date>=latest.date)?story:latest,null);
  const image=leadImage(lead?.image);
  let body='<p class="call-sheet-edition">No edition has been published yet.</p>';
  if(edition.length){
    const others=edition.filter(r=>r!==lead);
    const firstFringe=others.find(r=>!isNews(r));
    const firstNews=others.find(isNews);
    const featured=[firstNews,firstFringe,...others].filter((r,i,a)=>r&&a.indexOf(r)===i).slice(0,2);
    const more=others.filter(r=>!featured.includes(r));
    body='<p class="call-sheet-edition"><span>Latest edition</span> <time datetime="'+e(date)+'">'+e(ordinalDateLabel(date))+'</time></p>\n'+
      '<div class="call-sheet-grid">'+(lead?
        '<article class="call-sheet-lead'+(image?'':' call-sheet-lead-text')+'">'+
        '<div class="call-sheet-lead-copy"><span class="call-sheet-label">'+label(lead)+'</span>'+
        (lead.date!==date?' <time class="call-sheet-label" datetime="'+e(lead.date)+'">'+e(ordinalDateLabel(lead.date))+'</time>':'')+
        '<h2><a href="'+e(lead.url)+'">'+e(lead.title)+'</a></h2>'+
        (lead.description?'<p>'+e(lead.description)+'</p>':'')+'</div>'+image+'</article>':'')+
      (featured.length?'<ul class="call-sheet-side" aria-label="Also in this edition">'+featured.map(r=>item(r)).join('')+'</ul>':'')+'</div>'+
      (more.length?'<section class="call-sheet-more"><h3>More from this edition</h3><ul>'+more.map(r=>item(r,true)).join('')+'</ul></section>':'');
    const friday=rows.filter(r=>!isNews(r)&&r.date<=date&&new Date(r.date+'T12:00:00Z').getUTCDay()===5).map(r=>r.date).sort().at(-1);
    // Show that Friday's coverage only through the weekend; mark it as coverage, not a live listings check.
    if(friday&&(new Date(date+'T12:00:00Z')-new Date(friday+'T12:00:00Z'))<=2*86400000){
      const picks=rows.filter(r=>r.date===friday&&!isNews(r)).slice(0,3);
      if(picks.length)body+='<section class="call-sheet-friday"><span class="call-sheet-label">Friday fringe picks</span><h3>Three shows on our radar</h3><ul>'+picks.map(r=>'<li><a href="'+e(r.url)+'">'+e(r.title)+'</a><p>'+e(r.fringePickNote||r.description)+'</p></li>').join('')+'</ul><p><a href="/london-fringe-theatre/calendar/">See what’s on this week</a></p></section>';
    }
  }
  return html.slice(0,html.indexOf(start)+start.length)+'\n'+body+'\n'+html.slice(html.indexOf(end));
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  const [page='index.html',indexPath='news/editorial-index.json']=process.argv.slice(2);
  fs.writeFileSync(page,renderHomeEdition(fs.readFileSync(page,'utf8'),JSON.parse(fs.readFileSync(indexPath,'utf8'))));
}
