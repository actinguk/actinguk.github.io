import { WORLD_LAND, COUNTRY_POINTS } from "./world-map.js";

export const LOGIN = `<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Private statistics | Acting UK</title><link rel="stylesheet" href="/app.css"></head>
<body class="login-body"><main class="login-panel"><p class="eyebrow">ACTING UK / OWNER ACCESS</p><h1>Site statistics</h1>
<p>Private visitor analytics. Enter your password to continue.</p><form method="post" action="/login">
<label for="password">Password</label><input id="password" type="password" name="password" required autocomplete="current-password" autofocus maxlength="512">
<button type="submit">Unlock dashboard</button></form><p class="muted">Access is protected by a server-side password and an expiring secure session.</p></main></body></html>`;
export const DASHBOARD = `<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Analytics | Acting UK</title><link rel="stylesheet" href="/app.css"></head>
<body><header class="mast"><div><span class="eyebrow">ACTING UK / PRIVATE ANALYTICS</span><h1>Statistics</h1></div>
<form method="post" action="/logout"><button class="quiet" type="submit">Sign out</button></form></header>
<main class="container"><section class="toolbar"><p class="muted">Reports start when tracking was activated. Calendar dates use UTC.</p>
<form id="date-filter" class="date-filter" aria-label="Reporting period">
<label class="period-label" for="period">Period <select id="period"><option value="1">One day (hourly)</option><option value="7">Last 7 days</option><option value="30" selected>Last 30 days</option><option value="90">Last 90 days</option><option value="365">Last year</option><option value="all">All time</option><option value="custom">Custom dates</option></select></label>
<div id="single-date" hidden><label for="day-date">UTC date <input id="day-date" type="date"><small> Leave blank for today</small></label><button type="submit">Apply date</button></div>
<div id="custom-dates" hidden><label for="start-date">Start date <input id="start-date" type="date"></label><label for="end-date">End date <input id="end-date" type="date"></label><button type="submit">Apply dates</button></div>
</form><button type="button" id="refresh">Refresh stats</button></section>
<p id="status" role="status" class="status">Loading statistics…</p>
<section class="metrics" aria-label="Summary">
<div class="metric"><span>Page views</span><strong id="views">—</strong></div>
<div class="metric"><span id="visitor-total-label">Estimated visitor-days</span><strong id="visitors">—</strong></div>
<div class="metric"><span>Headshot website clicks</span><strong id="headshots">—</strong></div>
<div class="metric"><span>Audio plays</span><strong id="audio">—</strong></div></section>
<section class="panel trend-panel"><div class="heading"><h2>Page views over time</h2><small id="range"></small></div><div id="trend" class="trend" aria-label="Pageviews for the selected period"></div></section>
<div class="twocol">
<section class="panel trend-panel"><h2>Estimated visitors over time</h2><p id="visitor-note" class="muted">Daily estimates, not unique people across the whole range.</p><div id="trend-visitors" class="trend"></div><details id="hour-table" hidden><summary>Show hourly counts</summary><table aria-label="Estimated visitors by hour in UTC"><thead><tr><th scope="col">Hour (UTC)</th><th scope="col">Estimated visitors</th></tr></thead><tbody id="hour-rows"></tbody></table></details></section>
<section class="panel trend-panel"><h2>Headshot website clicks over time</h2><p class="muted">Clicks from Acting UK to kirill.co.uk.</p><div id="trend-headshots" class="trend"></div></section>
<section class="panel trend-panel"><h2>Audio plays over time</h2><p class="muted">Article narration playback starts.</p><div id="trend-audio" class="trend"></div></section>
</div>
<section class="panel" aria-labelledby="headshot-funnel-title">
<h2 id="headshot-funnel-title">Acting Headshots London</h2>
<p class="muted">Guide views, gallery impressions and clicks to kirill.co.uk. These are page visits, not unique people.</p>
<table><thead><tr><th scope="col">Step</th><th scope="col">Selected period</th></tr></thead><tbody id="headshot-funnel-rows"></tbody></table>
<p class="muted" id="headshot-funnel-note"></p>
</section>
<section class="panel" aria-labelledby="headshot-referral-title">
<div class="heading"><h2 id="headshot-referral-title">Headshot referral details</h2><small>Private · clicks to kirill.co.uk</small></div>
<p class="muted">Recent clicks show their exact received time in UTC, estimated country and region, platform, originating page, referring website and destination. VPNs, in-app browsers and missing referrers can affect these estimates. Individual click records without identifiers are retained for seven UTC calendar days; breakdowns persist as daily counts. Older archived clicks may only have totals.</p>
<p class="muted" id="headshot-referral-note"></p>
<div class="table-scroll"><table class="referral-table"><thead><tr><th>Time (UTC)</th><th>Country / region</th><th>Device / OS / browser</th><th>Acting UK page / edition</th><th>Referring site / channel</th><th>Destination</th><th>Clicks</th></tr></thead><tbody id="headshot-referral-rows"></tbody></table></div>
<div class="twocol referral-breakdowns"><div><h3>Countries</h3><table><thead><tr><th>Country</th><th>Clicks</th></tr></thead><tbody id="referral-countries"></tbody></table></div><div><h3>Regions</h3><table><thead><tr><th>Country / region</th><th>Clicks</th></tr></thead><tbody id="referral-regions"></tbody></table></div>
<div><h3>Devices</h3><table><thead><tr><th>Device</th><th>Clicks</th></tr></thead><tbody id="referral-devices"></tbody></table></div><div><h3>Operating systems</h3><table><thead><tr><th>System</th><th>Clicks</th></tr></thead><tbody id="referral-systems"></tbody></table></div>
<div><h3>Browsers</h3><table><thead><tr><th>Browser</th><th>Clicks</th></tr></thead><tbody id="referral-browsers"></tbody></table></div><div><h3>Referring websites</h3><table><thead><tr><th>Source</th><th>Clicks</th></tr></thead><tbody id="referral-referrers"></tbody></table></div>
<div><h3>Acting UK source pages</h3><table><thead><tr><th>Page</th><th>Clicks</th></tr></thead><tbody id="referral-pages"></tbody></table></div><div><h3>Destination on kirill.co.uk</h3><table><thead><tr><th>Path</th><th>Clicks</th></tr></thead><tbody id="referral-destinations"></tbody></table></div>
<div><h3>Acquisition channels</h3><table><thead><tr><th>Channel</th><th>Clicks</th></tr></thead><tbody id="referral-channels"></tbody></table></div><div><h3>Language editions</h3><table><thead><tr><th>Edition</th><th>Clicks</th></tr></thead><tbody id="referral-editions"></tbody></table></div></div>
</section>
<section class="panel map-panel">
<div class="heading"><h2>Where visits came from</h2><label for="map-metric">Map shows <select id="map-metric"><option value="visitors">Estimated visitor-days</option><option value="views">Pageviews</option></select></label></div>
<p class="muted">Dots are placed at country markers, not at visitor locations. Busy countries are grouped and show their exact count.</p>
<div id="country-map" class="country-map"></div>
<p id="map-info" class="map-info" aria-live="polite"></p>
<p class="muted">Country geography: <a href="https://www.naturalearthdata.com/about/terms-of-use/" target="_blank" rel="noopener noreferrer">Natural Earth</a>.</p>
</section>
<div class="twocol"><section class="panel"><h2>Popular pages</h2><table><thead><tr><th>Page</th><th>Views</th></tr></thead><tbody id="pages"></tbody></table></section>
<section class="panel"><h2>Traffic sources</h2><table><thead><tr><th>Source</th><th>Views</th></tr></thead><tbody id="referrers"></tbody></table></section></div>
<div class="twocol"><section class="panel"><h2>Countries</h2><table><thead><tr><th>Country code</th><th>Views</th></tr></thead><tbody id="countries"></tbody></table></section>
<section class="panel"><h2>Devices</h2><table><thead><tr><th>Device</th><th>Views</th></tr></thead><tbody id="devices"></tbody></table></section></div>
<div class="twocol"><section class="panel"><h2>Browsers</h2><table><thead><tr><th>Browser family</th><th>Views</th></tr></thead><tbody id="browsers"></tbody></table></section>
<section class="panel"><h2>Operating systems</h2><table><thead><tr><th>OS family</th><th>Views</th></tr></thead><tbody id="systems"></tbody></table></section></div>
<div class="twocol"><section class="panel"><h2>Acquisition channels</h2><table><thead><tr><th>Channel</th><th>Views</th></tr></thead><tbody id="channels"></tbody></table></section>
<section class="panel"><h2>Search engines</h2><table><thead><tr><th>Engine</th><th>Referred views</th></tr></thead><tbody id="engines"></tbody></table><p class="muted">Based on the referrer the browser sends. In-app and private traffic can appear as direct or unknown.</p></section></div>
<section class="panel"><h2>Interactions</h2><table><thead><tr><th>Action</th><th>Count</th></tr></thead><tbody id="actions"></tbody></table></section>
<section class="panel"><div class="heading"><h2>Google search keywords</h2><a href="https://search.google.com/search-console/performance/search-analytics" target="_blank" rel="noopener noreferrer">Open Search Console</a></div>
<p class="muted">Google hides some search queries. This separate snapshot shows real terms from your latest Search Console Queries CSV. It is not filtered by the visitor date picker and does not identify visitors.</p>
<div class="import"><label for="csv">Import Search Console Queries CSV</label><input type="file" id="csv" accept=".csv,text/csv"><button type="button" id="import">Import</button><span id="import-status" role="status"></span></div>
<div class="table-scroll"><table><thead><tr><th>Search query</th><th>Clicks</th><th>Impressions</th><th>CTR</th><th>Position</th></tr></thead><tbody id="keywords"></tbody></table></div></section>
<footer class="foot">Data begins when the collector is activated. Visitor-days count anonymous daily estimates, not identifiable people; totals exclude blocked scripts and browsers respecting tracking opt-outs. Completed days are kept as aggregate totals without visitor identifiers. Individual event rows are removed after successful aggregation; a short-lived headshot click log contains no visitor identifiers.</footer>
</main><script src="/app.js" defer></script></body></html>`;
export const STYLES = `:root{color-scheme:light;font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:#f6f3ee;color:#242a29}*{box-sizing:border-box}
body{margin:0;line-height:1.5}h1,h2,p{margin-top:0}h1{font-family:Georgia,serif;font-size:clamp(2rem,4vw,3.5rem);font-weight:500;letter-spacing:-.045em;margin-bottom:0}h2{font-family:Georgia,serif;font-size:1.35rem;font-weight:500;letter-spacing:-.02em}
.eyebrow{font-size:.67rem;letter-spacing:.18em;font-weight:700;color:#94612b}.muted,.foot,.status{font-size:.88rem;color:#66706f}
.mast{display:flex;justify-content:space-between;align-items:center;padding:24px max(20px,calc((100vw - 1200px)/2));background:#26312b;color:#f5efe5;gap:18px}.mast h1{font-size:2.2rem;margin:7px 0 0}
.container{max-width:1248px;margin:0 auto;padding:34px 24px 80px}.toolbar{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap}
select,input,button{font:inherit;border-radius:4px}select,input[type=password],input[type=file]{padding:10px;border:1px solid #aab1ae;background:white;color:#242a29}
button{padding:10px 16px;border:0;background:#26312b;color:white;cursor:pointer}button:hover{background:#414f44}button.quiet{background:transparent;border:1px solid #b9c0b8;color:#f5efe5}.period-label{display:flex;align-items:center;gap:10px;font-weight:600;font-size:.86rem}
.date-filter,#custom-dates,#single-date{display:flex;gap:10px;align-items:center;flex-wrap:wrap}#custom-dates[hidden],#single-date[hidden],#hour-table[hidden]{display:none}input[type=date]{padding:9px;border:1px solid #aab1ae;background:white}.trend{min-width:0}.metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:15px;margin:22px 0}.metric,.panel{border:1px solid #e6e4df;background:#fff;border-radius:6px}
.metric{padding:22px}.metric span{display:block;color:#66706f;font-size:.79rem;margin-bottom:12px}.metric strong{font-size:clamp(1.55rem,2.6vw,2.3rem);font-weight:600;font-variant-numeric:tabular-nums}
.panel{padding:24px;margin-bottom:16px;min-width:0}.heading{display:flex;justify-content:space-between;align-items:baseline;gap:12px}.heading a{color:#406154;font-size:.8rem}.twocol{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
table{width:100%;border-collapse:collapse;text-align:left;font-size:.83rem}th,td{padding:9px 4px;border-bottom:1px solid #edf0ed;overflow-wrap:anywhere}
th{color:#64716b;font-size:.75rem;font-weight:600}td:last-child,th:last-child{text-align:right;font-variant-numeric:tabular-nums}td:first-child{max-width:280px}tr:last-child td{border:0}.table-scroll{overflow-x:auto}.referral-table{min-width:850px}.referral-breakdowns{margin-top:24px}.referral-breakdowns h3{margin:0 0 5px;font-size:.92rem}.referral-breakdowns>div{min-width:0}
.trend{min-height:182px;position:relative}.trend svg{display:block;width:100%;height:auto;overflow:visible}
.chart-grid{stroke:#e5e9e4;stroke-width:1;vector-effect:non-scaling-stroke}
.chart-axis{stroke:#aab4ad;stroke-width:1;vector-effect:non-scaling-stroke}
.chart-bar{fill:#789489}.chart-visitors .chart-bar{fill:#6f82a0}.chart-headshots .chart-bar{fill:#a76d4d}.chart-audio .chart-bar{fill:#8472a2}.chart-bar:hover,.chart-bar:focus,.chart-bar[data-highlighted]{fill:#9b683b;outline:none}
.chart-detail{position:absolute;box-sizing:border-box;z-index:2;display:grid;gap:3px;max-width:100%;padding:8px 11px;color:#fff;background:#26352e;border-radius:5px;box-shadow:0 3px 10px #26352e25;line-height:1.3;font-size:.82rem;pointer-events:none;transform:translateY(-100%)}
.chart-detail[hidden]{display:none}
.chart-label{fill:#4d5e56;font:15px Arial,sans-serif}.chart-count{fill:#26312b;font:700 16px Arial,sans-serif}
.chart-caption{margin:8px 0 0;color:#66706f;font-size:.82rem}
.country-map{margin-top:16px;border:1px solid #e2e9e5;border-radius:8px;overflow:hidden;background:#eef3f0}
.country-map svg{display:block;width:100%;height:auto}.map-land{fill:#d6e1d9;stroke:#a9b7ae;stroke-width:.7;vector-effect:non-scaling-stroke}
.map-dot{fill:#ad5d39;stroke:white;stroke-width:1;vector-effect:non-scaling-stroke;pointer-events:none}
.map-hit{fill:transparent;stroke:transparent;stroke-width:2;vector-effect:non-scaling-stroke}
.map-country{cursor:pointer;outline:none}.map-country:hover .map-hit,.map-country:focus .map-hit{stroke:#253830}
.map-badge{fill:#784529;stroke:white;stroke-width:1;vector-effect:non-scaling-stroke}
.map-count{fill:white;font:700 11px Arial,sans-serif;pointer-events:none}
.map-info{margin:12px 0 5px;min-height:1.5em;color:#35493d;font-size:.9rem}
.map-panel .heading{flex-wrap:wrap}.map-panel .heading label{font-size:.85rem}
.trend-panel .heading small{white-space:nowrap}
@media(max-width:750px){.trend-panel{grid-column:1/-1}}
.import{display:flex;align-items:center;flex-wrap:wrap;gap:12px;margin:18px 0 20px;font-size:.82rem}.import input{max-width:100%}
.foot{border-top:1px solid #dfded7;padding-top:22px;margin-top:16px}.login-body{display:grid;place-items:center;min-height:100vh;padding:24px;background:#26312b}
.login-panel{max-width:440px;width:100%;padding:42px;background:#f9f8f4;border-radius:6px;box-shadow:0 25px 90px #151b17aa}.login-panel h1{margin:10px 0 18px}
.login-panel label{display:block;font-size:.87rem;font-weight:600;margin-bottom:8px}.login-panel input,.login-panel button{width:100%;margin-bottom:14px}.login-panel .muted{margin-top:14px}
@media(max-width:750px){.metrics,.twocol{grid-template-columns:repeat(2,minmax(0,1fr))}.panel{padding:17px}.mast{padding:20px}}
@media(max-width:600px){.chart-label{font-size:22px}.chart-count{font-size:23px}}
@media(max-width:460px){.metrics,.twocol{grid-template-columns:1fr}.container{padding:24px 14px 60px}.metric{padding:16px}.mast h1{font-size:1.7rem}}`;
export const CLIENT = `(() => {
"use strict";
const LAND=${JSON.stringify(WORLD_LAND)};
const CENTRES=${JSON.stringify(COUNTRY_POINTS)};
const id=(x)=>document.getElementById(x);
const fmt=(value)=>Number(value||0).toLocaleString("en-GB");
const status=id("status");
function table(name,items,columns) {
  const target=id(name);target.replaceChildren();
  if(!items.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=columns.length;td.textContent="No data yet";tr.append(td);target.append(tr);return;}
  for(const item of items){const tr=document.createElement("tr");for(const fn of columns){const td=document.createElement("td");td.textContent=fn(item);tr.append(td);}target.append(tr);}
}
function trend(data,targetId,series,metric,singular,plural,comparison) {
  const target=id(targetId);target.replaceChildren();
  const unit=data.granularity;
  if(unit==="hour"&&!data.hourly.available){
    target.textContent="Hourly breakdown wasn’t saved for this date. The daily totals above are still available.";
    return;
  }
  const timed=series.filter(row=>Number(row.value)>0);
  if(!timed.length&&unit!=="hour"){target.textContent="No "+plural+" recorded in this period.";return;}
  const millis=86400000;
  const pad=n=>String(n).padStart(2,"0");
  const offset=label=>{
    if(unit==="hour")return Number(label);
    if(unit==="year")return Number(label.slice(0,4));
    if(unit==="month")return Number(label.slice(0,4))*12+Number(label.slice(5,7))-1;
    return Math.floor(Date.parse(label+"T00:00:00Z")/millis);
  };
  const shortDate=(i,includeYear=false)=>{
    if(unit==="hour")return pad(i)+":00"+(includeYear?" UTC":"");
    if(unit==="year")return String(i);
    const full=unit==="month"?String(Math.floor(i/12)).padStart(4,"0")+"-"+pad(i%12+1)+"-01":new Date(i*millis).toISOString().slice(0,10);
    const month=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][Number(full.slice(5,7))-1];
    if(unit==="month")return month+" "+full.slice(0,4);
    return Number(full.slice(8,10))+" "+month+(includeYear?" "+full.slice(0,4):"");
  };
  const dualMetric=metric==="views";
  const visitorByBucket=Array.isArray(comparison)?new Map(comparison.map(row=>[offset(row.label),row.value])):null;
  const visitorLabel=unit==="hour"||unit==="day"?"Estimated visitors":"Estimated visitor-days";
  const points=timed.map(r=>({i:offset(r.label),value:Number(r.value)})).filter(r=>Number.isFinite(r.i)).sort((a,b)=>a.i-b.i);
  if(!points.length&&unit!=="hour"){target.textContent="No "+plural+" recorded in this period.";return;}
  const first=unit==="hour"?0:data.all?points[0].i:offset(data.start);const last=unit==="hour"?23:offset(data.end);
  if(!Number.isFinite(first)||!Number.isFinite(last)||last<first)return;
  const slots=last-first+1;
  const width=800,height=246,left=64,right=26,top=24,base=196,plot=width-left-right;
  const number=n=>Number(n.toFixed(3));
  const x=i=>left+plot*(i-first+0.5)/slots;
  const max=points.reduce((v,p)=>Math.max(v,p.value),1);
  const scale=Math.pow(10,Math.floor(Math.log10(Math.max(1,max/4))));
  const tick=[1,2,5,10].map(n=>n*scale).find(n=>n>=max/4)||scale*10;
  const high=Math.ceil(max/tick)*tick;
  const y=value=>base-(base-top)*value/high;
  const svgNS="http://www.w3.org/2000/svg";
  const add=(kind,attrs,value,parent)=>{
    const node=document.createElementNS(svgNS,kind);
    for(const [key,val] of Object.entries(attrs))node.setAttribute(key,String(val));
    if(value!==undefined)node.textContent=value;
    parent?.append(node);return node;
  };
  const viewLabel=value=>fmt(value)+" "+(value===1?singular:plural);
  const summary=points.length===1?shortDate(points[0].i,true)+": "+viewLabel(points[0].value):fmt(points.length)+" "+unit+" buckets with recorded "+plural;
  const svg=add("svg",{viewBox:"0 0 "+width+" "+height,role:dualMetric?"group":"img",class:"chart-"+metric,"aria-label":plural+" over time. "+summary});
  for(let value=0;value<=high;value+=tick){
    add("line",{x1:left,y1:y(value),x2:width-right,y2:y(value),class:value===0?"chart-axis":"chart-grid"},undefined,svg);
    add("text",{x:left-11,y:y(value)+5,"text-anchor":"end",class:"chart-label"},fmt(value),svg);
  }
  const bw=Math.min(38,Math.max(1,0.66*plot/slots));
  let detail,detailDate,detailViews,detailVisitors,active,hovered,focused;
  if(dualMetric){
    detail=document.createElement("div");detail.className="chart-detail";detail.hidden=true;detail.setAttribute("aria-hidden","true");
    detailDate=document.createElement("strong");detailViews=document.createElement("span");detailVisitors=document.createElement("span");
    detail.append(detailDate,detailViews,detailVisitors);
  }
  const refreshDetail=(entry)=>{
    if(active && active!==entry)active.bar.removeAttribute("data-highlighted");
    active=entry;
    detail.hidden=!entry;
    if(!entry)return;
    entry.bar.setAttribute("data-highlighted","");
    detailDate.textContent=entry.date;
    detailViews.textContent="Page views: "+fmt(entry.views);
    detailVisitors.textContent=visitorLabel+": "+entry.visitors;
    const box=target.getBoundingClientRect(),barBox=entry.bar.getBoundingClientRect();
    const room=Math.max(0,box.width-detail.offsetWidth);
    const ideal=barBox.left-box.left+(barBox.width-detail.offsetWidth)/2;
    detail.style.left=Math.max(0,Math.min(room,ideal))+"px";
    detail.style.top=(barBox.top-box.top-8)+"px";
  };
  for(const p of points){
    const bar=add("rect",{x:number(x(p.i)-bw/2),y:number(y(p.value)),width:number(bw),height:number(base-y(p.value)),rx:2,class:"chart-bar",tabindex:0},undefined,svg);
    if(dualMetric){
      const entry={bar,date:shortDate(p.i,true),views:p.value,visitors:visitorByBucket?fmt(visitorByBucket.get(p.i)):"Not available"};
      bar.setAttribute("aria-label",entry.date+": "+fmt(entry.views)+" page views; "+visitorLabel.toLowerCase()+": "+entry.visitors);
      bar.addEventListener("pointerenter",e=>{if(e.pointerType!=="touch"){hovered=entry;refreshDetail(entry);}});
      bar.addEventListener("pointerleave",()=>{if(hovered===entry){hovered=null;refreshDetail(focused);}});
      bar.addEventListener("focus",()=>{focused=entry;refreshDetail(hovered||entry);});
      bar.addEventListener("blur",()=>{if(focused===entry){focused=null;refreshDetail(hovered);}});
      bar.addEventListener("click",()=>refreshDetail(entry));
      bar.addEventListener("keydown",e=>{if(e.key==="Escape"){hovered=null;refreshDetail(null);}});
    }else add("title",{},shortDate(p.i,true)+": "+viewLabel(p.value),bar);
    if(points.length===1||slots<=8)add("text",{x:number(x(p.i)),y:number(y(p.value)-7),"text-anchor":"middle",class:"chart-count"},fmt(p.value),svg);
  }
  const ticks=Math.min(5,slots),crossYear=unit==="day"&&new Date(first*millis).getUTCFullYear()!==new Date(last*millis).getUTCFullYear();
  for(let k=0;k<ticks;k++){
    const i=first+(ticks===1?0:Math.round((last-first)*k/(ticks-1)));
    const anchor=ticks===1?"middle":k===0?"start":k===ticks-1?"end":"middle";
    const xpos=ticks===1?x(i):k===0?left:k===ticks-1?width-right:x(i);
    add("text",{x:number(xpos),y:225,"text-anchor":anchor,class:"chart-label"},shortDate(i,crossYear),svg);
  }
  target.append(svg);
  const caption=document.createElement("p");caption.className="chart-caption";caption.textContent=summary+(unit==="hour"?". Times are UTC.":". Blank stretches have no recorded "+plural+".");
  target.append(caption);
  if(detail)target.append(detail);
}
let mapData=null;
const regionName=typeof Intl.DisplayNames==="function"?new Intl.DisplayNames(["en-GB"],{type:"region",fallback:"code"}):null;
function countryName(code){
  try{return regionName?.of(code)||code;}catch{return code;}
}
function renderMap(data){
  const container=id("country-map"),info=id("map-info");
  const visitors=id("map-metric").value!=="views";
  const rows=visitors?(data.country_visitors||[]):(data.countries||[]);
  const unit=visitors?"estimated visitor-days":"pageviews";
  const countText=n=>fmt(n)+" "+(n===1?(visitors?"estimated visitor-day":"pageview"):unit);
  const NS="http://www.w3.org/2000/svg";
  function make(tag,attrs,parent,text){
    const e=document.createElementNS(NS,tag);
    for(const [k,v] of Object.entries(attrs))e.setAttribute(k,String(v));
    if(text!==undefined)e.textContent=text;
    parent?.append(e);return e;
  }
  const svg=make("svg",{viewBox:"0 0 960 445",role:"group","aria-label":"Approximate geographic distribution of "+unit});
  make("path",{d:LAND,class:"map-land","fill-rule":"evenodd"},svg);
  let shown=0,missing=0,countries=0;
  for(const row of rows){
    const n=Number(row.value),point=CENTRES[row.label];
    if(!Number.isSafeInteger(n)||n<1)continue;
    if(!point){missing+=n;continue;}
    shown+=n;countries++;
    const [x,y]=point,name=countryName(row.label),description=name+": "+countText(n);
    const g=make("g",{class:"map-country",tabindex:0,role:"button","aria-label":description},svg);
    make("title",{},g,description);
    const large=n>8,r=large?Math.min(24,Math.max(12,8+2*Math.log2(n))):n===1?8:13;
    make("circle",{cx:x,cy:y,r:r+2,class:"map-hit"},g);
    if(large){
      make("circle",{cx:x,cy:y,r,class:"map-badge"},g);
      make("text",{x,y:y+4,"text-anchor":"middle",class:"map-count"},g,n>999?"999+":String(n));
    }else for(let i=0;i<n;i++){
      const angle=i*2.39996323,rad=i===0?0:3.5*Math.sqrt(i);
      make("circle",{cx:x+Math.cos(angle)*rad,cy:y+Math.sin(angle)*rad,r:n===1?5:3,class:"map-dot"},g);
    }
    const show=()=>{info.textContent=description;};
    g.addEventListener("click",show);g.addEventListener("focus",show);
    g.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();show();}});
  }
  container.replaceChildren(svg);
  info.textContent=(countries?countText(shown)+" mapped across "+countries+(countries===1?" country.":" countries."):"No country data recorded for this period.")+
    (missing?" "+countText(missing)+" could not be mapped.":"");
}
id("map-metric").addEventListener("change",()=>{if(mapData)renderMap(mapData);});
function dateParams(){
 const period=id("period").value, q=new URLSearchParams();
 if(period==="all")q.set("period","all");
 else if(period==="1"){
  const day=id("day-date").value;
  q.set("days","1");
  if(day){q.set("start",day);q.set("end",day);}
 } else if(period==="custom"){
  const start=id("start-date").value,end=id("end-date").value;
  if(!start||!end||start>end)throw Error("Choose a start and end date in order.");
  q.set("start",start);q.set("end",end);
 } else q.set("days",period);
 return q.toString();
}
let serial=0,lastLoaded=0,loading=false;
async function load(){
 const own=++serial;loading=true;id("refresh").disabled=true;status.textContent="Loading statistics…";
 try{
   const response=await fetch("/api/stats?"+dateParams(),{credentials:"same-origin",cache:"no-store"});
   if(response.status===401){location.reload();return;}if(!response.ok){const error=await response.json().catch(()=>({}));throw Error(error.error||"Server returned "+response.status);}
   const data=await response.json();if(own!==serial)return;
   id("views").textContent=fmt(data.overview.views);
   id("visitors").textContent=fmt(data.overview.visitor_days);
   const hourly=data.hourly;
   id("visitor-total-label").textContent=hourly?"Estimated visitors in this day":"Estimated visitor-days";
   id("visitor-note").textContent=hourly?
     "Estimates are deduplicated within each hour. Someone active in two hours is counted in both, but only once in the daily total.":
     "Daily estimates, not unique people across the whole range.";
   id("range").textContent=hourly?data.start+" · hourly (UTC)":(data.all?"All time":data.start+" to "+data.end)+" · "+data.granularity+" buckets";
   id("hour-table").hidden=!hourly?.available;
   if(hourly?.available){
     const counts=Object.fromEntries(hourly.series.visitors.map(x=>[Number(x.label),x.value]));
     const hours=Array.from({length:24},(_,hour)=>({hour,value:hour<=hourly.throughHour?fmt(counts[hour]):"—"}));
     table("hour-rows",hours,[x=>String(x.hour).padStart(2,"0")+":00",x=>x.value]);
   }
   const find=(key)=>Number((data.actions.find(x=>x.label===key)||{}).value||0);
   id("headshots").textContent=fmt(find("headshot_click"));id("audio").textContent=fmt(find("audio_play"));
   const trends=(hourly?hourly.series:data.trends)||{};
   const view=hourly?{...data,granularity:"hour"}:data;
   trend(view,"trend",trends.views||data.daily||[],"views","pageview","pageviews",trends.visitors);
   trend(view,"trend-visitors",trends.visitors||[],"visitors",hourly?"estimated visitor":"estimated visitor-day",hourly?"estimated visitors":"estimated visitor-days");
   trend(view,"trend-headshots",trends.headshots||[],"headshots","headshot click","headshot clicks");
   trend(view,"trend-audio",trends.audio||[],"audio","audio play","audio plays");
   const referrals=data.headshotReferrals;
   if(referrals) {
     const rows=referrals.recent||[];
     const unknown=x=>x==="ZZ"||x==="XX"?"Unknown":countryName(x);
     const detailed=(referrals.breakdown?.countries||[]).reduce((n,row)=>n+Number(row.value),0);
     id("headshot-referral-note").textContent=fmt(detailed)+" clicks have detailed breakdowns in the selected period; "+fmt(find("headshot_click"))+" total clicks. "+
       (referrals.truncated?"Showing the most recent "+referrals.recentLimit+" records.":"Showing all available recent records for the selected period.");
     table("headshot-referral-rows",rows,[
       x=>String(x.at||"").replace("T"," ").replace(/\\.\\d+Z$/,"").replace(/Z$/,""),
       x=>unknown(x.country)+" / "+x.region,x=>[x.device,x.os,x.browser].join(" / "),
       x=>x.page+" ("+x.edition+")",x=>x.referrer+" / "+x.channel,x=>x.destination,x=>fmt(x.count)
     ]);
     for(const key of ["countries","regions","devices","systems","browsers","referrers","pages","destinations","channels","editions"])
       table("referral-"+key,referrals.breakdown[key]||[],[x=>key==="countries"?unknown(x.label):key==="regions"?unknown(x.label.slice(0,2))+x.label.slice(2):x.label,x=>fmt(x.value)]);
   }
   const funnel=data.headshotFunnel;
   const hasFunnel=!!funnel&&[funnel.trackedViews,funnel.galleryViews,funnel.photoClicks,funnel.priceClicks,funnel.portfolioClicks].some(x=>x>0);
   const observed=key=>hasFunnel?fmt(funnel[key]):"—";
   const funnelRows=[
     ["English guide page views (includes earlier views)",funnel?fmt(funnel.pageViews):"—"],
     ["Guide opens with gallery tracking",observed("trackedViews")],
     ["Visits that saw a gallery photo",observed("galleryViews")],
     ["Visits with a photo click",observed("photoClicks")],
     ["Photo click-through rate",hasFunnel&&funnel.photoCTR!=null?new Intl.NumberFormat("en-GB",{style:"percent",maximumFractionDigits:2}).format(funnel.photoCTR):"—"],
     ["Visits with a prices click",observed("priceClicks")],
     ["Visits with a full portfolio click",observed("portfolioClicks")]
   ];
   table("headshot-funnel-rows",funnelRows,[x=>x[0],x=>x[1]]);
   id("headshot-funnel-note").textContent=hasFunnel?
     "Photo rate = visits with a photo click ÷ visits that saw a photo. Detailed counters start when gallery tracking was added. Legacy page views are shown separately.":
     "No detailed activity recorded in this period. Earlier page views cannot tell us whether the photos were seen or clicked.";
   mapData=data;renderMap(data);
   table("pages",data.pages,[x=>x.label,x=>fmt(x.value)]);
   table("referrers",data.referrers,[x=>x.label,x=>fmt(x.value)]);
   table("countries",data.countries,[x=>x.label,x=>fmt(x.value)]);
   table("devices",data.devices,[x=>x.label,x=>fmt(x.value)]);
   table("actions",data.actions.filter(x=>!/^headshot_(?:guide_view|gallery_view|gallery_click|price_click|portfolio_click)$/.test(x.label)),[x=>x.label.replaceAll("_"," "),x=>fmt(x.value)]);
   for(const key of ["browsers","systems","channels","engines"])table(key,data[key],[x=>x.label,x=>fmt(x.value)]);
   table("keywords",data.terms,[x=>x.label,x=>fmt(x.clicks),x=>fmt(x.impressions),x=>(Number(x.ctr)*100).toFixed(1)+"%",x=>Number(x.position).toFixed(1)]);
   lastLoaded=Date.now();status.textContent="Updated "+new Date(lastLoaded).toLocaleTimeString("en-GB",{hour:"2-digit",minute:"2-digit",second:"2-digit"})+". Google search queries are reported separately.";
 }catch(e){if(own===serial)status.textContent=e.message;}finally{if(own===serial){loading=false;id("refresh").disabled=false;}}
}
const today=new Date().toISOString().slice(0,10),monthAgo=new Date(Date.now()-29*86400000).toISOString().slice(0,10);
id("day-date").max=today;
id("start-date").max=today;id("start-date").value=monthAgo;
id("end-date").max=today;id("end-date").value=today;
id("period").addEventListener("change",()=>{const custom=id("period").value==="custom";id("custom-dates").hidden=!custom;id("single-date").hidden=id("period").value!=="1";if(!custom)load();});
id("date-filter").addEventListener("submit",e=>{e.preventDefault();load();});
id("refresh").addEventListener("click",()=>load());
const onReturn=()=>{if(!document.hidden&&!loading&&Date.now()-lastLoaded>=3000&&
  (id("period").value!=="custom"||(id("start-date").value&&id("end-date").value)))load();};
document.addEventListener("visibilitychange",onReturn);
window.addEventListener("focus",onReturn);
id("import").addEventListener("click",async()=>{
 const file=id("csv").files[0],notice=id("import-status");if(!file){notice.textContent="Choose a CSV first";return;}
 if(file.size>200000){notice.textContent="CSV must be below 200 KB";return;}
 notice.textContent="Importing…";
 try{
  const result=await fetch("/api/import",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"text/csv"},body:await file.text()});
  const output=await result.json();if(!result.ok)throw Error(output.error||"Import failed");
  notice.textContent=fmt(output.imported)+" verified query rows imported";await load();
 }catch(e){notice.textContent=e.message;}
});
load();
})();`;
