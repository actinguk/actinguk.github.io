import assert from "node:assert/strict";
import vm from "node:vm";
import test from "node:test";
import { CLIENT, DASHBOARD } from "./dashboard.js";

test("stats refresh preserves the selected dates and doesn't poll a hidden tab",async()=>{
  const elements=new Map(), docEvents={}, winEvents={}, calls=[];
  const element=()=>({
    listeners:{}, value:"",textContent:"",disabled:false,hidden:false,style:{},setAttribute(){},
    addEventListener(name,fn){this.listeners[name]=fn;},
    replaceChildren(){},append(){},
  });
  const get=id=>{if(!elements.has(id))elements.set(id,element());return elements.get(id);};
  let now=Date.parse("2026-12-04T02:15:00Z");
  class Clock extends Date { static now(){return now;} }
  const document={hidden:false,getElementById:get,createElement:element,createElementNS:element,addEventListener(name,fn){docEvents[name]=fn;}};
  const window={addEventListener(name,fn){winEvents[name]=fn;}};
  const data={start:"2026-12-01",end:"2026-12-04",granularity:"day",overview:{views:3,visitor_days:2},
    daily:[],actions:[{label:"headshot_click",value:1},{label:"audio_play",value:2}],
    pages:[],referrers:[],countries:[],devices:[],browsers:[],systems:[],channels:[],engines:[],terms:[]};
  get("period").value="30";
  vm.runInNewContext(CLIENT,{document,window,Date:Clock,URLSearchParams,fetch:async url=>{calls.push(url);return {ok:true,status:200,json:async()=>data};}});
  await new Promise(setImmediate);
  assert.match(DASHBOARD,/id="refresh">Refresh stats/);
  assert.equal(get("headshots").textContent,"1");assert.equal(get("audio").textContent,"2");
  assert.match(get("status").textContent,/Updated /);
  get("period").value="custom";get("start-date").value="2025-01-01";get("end-date").value="2026-12-04";
  get("refresh").listeners.click();await new Promise(setImmediate);
  assert.equal(calls.at(-1),"/api/stats?start=2025-01-01&end=2026-12-04");
  now+=5000;document.hidden=true;docEvents.visibilitychange();assert.equal(calls.length,2);
  document.hidden=false;docEvents.visibilitychange();winEvents.focus();await new Promise(setImmediate);
  assert.equal(calls.length,3);assert.equal(calls[1],calls[2]);
  get("period").value="1";get("period").listeners.change();await new Promise(setImmediate);
  assert.equal(calls.at(-1),"/api/stats?days=1");
  assert.equal(get("single-date").hidden,false);
  get("day-date").value="2026-12-03";get("refresh").listeners.click();await new Promise(setImmediate);
  assert.equal(calls.at(-1),"/api/stats?days=1&start=2026-12-03&end=2026-12-03");
});

async function chartTest(data){
  const elements=new Map();
  function el(kind){return {kind,attrs:{},children:[],listeners:{},value:"",textContent:"",style:{},
    addEventListener(name,fn){this.listeners[name]=fn;},setAttribute(name,value){this.attrs[name]=value;},
    replaceChildren(...items){this.children=items;},append(...items){this.children.push(...items);},
    removeAttribute(name){delete this.attrs[name];},
    getBoundingClientRect(){return this.kind==="rect"?{left:Number(this.attrs.x),top:Number(this.attrs.y),width:Number(this.attrs.width)}:{left:0,top:0,width:800};},
    offsetWidth:170 };}
  const get=id=>{if(!elements.has(id))elements.set(id,el(id));return elements.get(id);};
  get("period").value="30";
  const obj={overview:{views:1,visitor_days:1},actions:[],pages:[],referrers:[],countries:[],devices:[],browsers:[],systems:[],channels:[],engines:[],terms:[],...data};
  const document={getElementById:get,createElement:el,createElementNS:(_,kind)=>el(kind),addEventListener(){}};
  vm.runInNewContext(CLIENT,{document,window:{addEventListener(){}},URLSearchParams,fetch:async()=>({ok:true,status:200,json:async()=>obj})});
  await new Promise(setImmediate);
  const chart=get("trend");chart.reportElements=elements;return chart;
}
test("a lone nonzero day occupies one narrow, dated bar within the whole selected period",async()=>{
  const t=await chartTest({start:"2026-11-05",end:"2026-12-04",granularity:"day",daily:[{label:"2026-12-04",value:1}]});
  const [svg,caption]=t.children;
  const bars=svg.children.filter(n=>n.kind==="rect");
  assert.equal(bars.length,1);
  assert.ok(Number(bars[0].attrs.width)<22);
  assert.ok(Number(bars[0].attrs.x)>730);
  assert.match(bars[0].attrs["aria-label"],/^4 Dec 2026: 1 page views;/);
  assert.ok(svg.children.some(n=>n.textContent==="5 Nov"));
  assert.ok(svg.children.some(n=>n.textContent==="4 Dec"));
  assert.ok(svg.children.some(n=>n.attrs.class==="chart-count"&&n.textContent==="1"));
  assert.match(caption.textContent,/Blank stretches/);
});
test("all-time begins at the first observed bucket and never turns a lone bucket into a full-width block",async()=>{
  const t=await chartTest({start:"0001-01-01",end:"2026-12-04",all:true,granularity:"month",daily:[{label:"2026-12",value:24}]});
  const svg=t.children[0],bar=svg.children.find(n=>n.kind==="rect");
  assert.deepEqual(svg.children.filter(n=>n.kind==="rect").map(n=>n.attrs.width),["38"]);
  assert.ok(Number(bar.attrs.x)>350&&Number(bar.attrs.x)<420);
  assert.ok(svg.children.some(n=>n.textContent==="Dec 2026"));
});
test("two distant days remain distinct with gaps; a truly empty selection displays a message",async()=>{
  const full=await chartTest({start:"2026-11-05",end:"2026-12-04",granularity:"day",daily:[{label:"2026-11-06",value:3},{label:"2026-12-03",value:1}]});
  const rects=full.children[0].children.filter(n=>n.kind==="rect");
  assert.equal(rects.length,2);assert.ok(Number(rects[1].attrs.x)-Number(rects[0].attrs.x)>600);
  assert.ok(Number(rects[0].attrs.height)>Number(rects[1].attrs.height));
  const empty=await chartTest({start:"2026-11-05",end:"2026-12-04",granularity:"day",daily:[]});
  assert.match(empty.textContent,/No pageviews recorded/);
  assert.equal(empty.children.length,0);
});


test("additional timeline panels and map show the chosen period without precise locations",async()=>{
  const range={start:"2026-12-01",end:"2026-12-04",granularity:"day",
    trends:{views:[{label:"2026-12-04",value:18}],visitors:[{label:"2026-12-04",value:9}],headshots:[{label:"2026-12-02",value:3}],audio:[{label:"2026-12-03",value:6}]},
    country_visitors:[{label:"GB",value:3},{label:"US",value:15},{label:"ZZ",value:2}],countries:[{label:"GB",value:45}]};
  const t=await chartTest(range);
  const e=t.reportElements;
  const titleFor=key=>e.get(key).children[0].children.find(n=>n.kind==="rect").children[0].textContent;
  assert.match(titleFor("trend-visitors"),/4 Dec 2026: 9 estimated visitor-days/);
  assert.match(titleFor("trend-headshots"),/2 Dec 2026: 3 headshot clicks/);
  assert.match(titleFor("trend-audio"),/3 Dec 2026: 6 audio plays/);
  const map=e.get("country-map").children[0];
  assert.ok(map.children.some(n=>n.kind==="path"&&n.attrs.d.startsWith("M")));
  const gb=map.children.find(n=>n.attrs["aria-label"]?.startsWith("United Kingdom:"));
  const us=map.children.find(n=>n.attrs["aria-label"]?.startsWith("United States:"));
  assert.equal(gb.children.filter(n=>n.attrs.class==="map-dot").length,3);
  assert.equal(us.children.filter(n=>n.attrs.class==="map-badge").length,1);
  assert.ok(us.children.some(n=>n.textContent==="15"));
  assert.match(e.get("map-info").textContent,/2 estimated visitor-days could not be mapped/);
  gb.listeners.click();assert.match(e.get("map-info").textContent,/United Kingdom: 3/);
  e.get("map-metric").value="views";e.get("map-metric").listeners.change();
  assert.match(e.get("map-info").textContent,/45 pageviews mapped/);
});


test("one-day view shows UTC hourly counts and labels older archive data unavailable",async()=>{
  const range={start:"2026-12-04",end:"2026-12-04",granularity:"day",
    hourly:{available:true,inProgress:true,throughHour:10,
      series:{views:[{label:"09",value:3}],visitors:[{label:"09",value:2}],headshots:[],audio:[]}}};
  const t=await chartTest(range);
  const els=t.reportElements;
  const visitors=els.get("trend-visitors").children[0];
  assert.match(visitors.children.find(n=>n.kind==="rect").children[0].textContent,/09:00 UTC: 2 estimated visitors/);
  assert.equal(els.get("hour-table").hidden,false);
  const rows=els.get("hour-rows").children;
  assert.equal(rows.length,24);
  assert.deepEqual(rows[9].children.map(td=>td.textContent),["09:00","2"]);
  assert.deepEqual(rows[11].children.map(td=>td.textContent),["11:00","—"]);
  const unavailable=await chartTest({...range,hourly:{available:false}});
  assert.match(unavailable.reportElements.get("trend-visitors").textContent,/wasn’t saved/);
  assert.equal(unavailable.reportElements.get("hour-table").hidden,true);
});

test("day column hover and focus show that bucket's page views and estimated visitors without clicking",async()=>{
  const day1="2026-12-01", day2="2026-12-04";
  const trends={views:[{label:day1,value:40},{label:day2,value:23}],
    visitors:[{label:day1,value:8},{label:day2,value:5}]};
  const {children:[svg,,tip]}=await chartTest({start:day1,end:day2,granularity:"day",trends});
  const [first,second]=svg.children.filter(el=>el.kind==="rect");
  assert.equal(tip.hidden,true);
  first.listeners.pointerenter({pointerType:"mouse"});
  assert.equal(tip.hidden,false);
  assert.deepEqual(tip.children.map(el=>el.textContent),["1 Dec 2026","Page views: 40","Estimated visitors: 8"]);
  assert.ok(Number.parseFloat(tip.style.top)<Number(first.attrs.y));
  first.listeners.pointerleave();
  assert.equal(tip.hidden,true);
  second.listeners.focus();
  assert.deepEqual(tip.children.map(el=>el.textContent),["4 Dec 2026","Page views: 23","Estimated visitors: 5"]);
  second.listeners.keydown({key:"Escape"});
  assert.equal(tip.hidden,true);
  second.listeners.blur();
  second.listeners.pointerenter({pointerType:"touch"});
  assert.equal(tip.hidden,true);
  second.listeners.click();
  assert.equal(tip.hidden,false);
  assert.equal(tip.children[2].textContent,"Estimated visitors: 5");
});
test("hover labels grouped visitor-days and does not substitute overall estimates for missing series",async()=>{
  const {children:[svg,,tip]}=await chartTest({start:"2026-08-01",end:"2026-12-04",granularity:"month",
    trends:{views:[{label:"2026-12",value:23}],visitors:[{label:"2026-12",value:5}]}});
  svg.children.find(el=>el.kind==="rect").listeners.pointerenter({pointerType:"mouse"});
  assert.deepEqual(tip.children.map(el=>el.textContent),["Dec 2026","Page views: 23","Estimated visitor-days: 5"]);
  const {children:[missingSvg,,missingTip]}=await chartTest({start:"2026-12-01",end:"2026-12-02",granularity:"day",daily:[{label:"2026-12-01",value:23}]});
  missingSvg.children.find(el=>el.kind==="rect").listeners.focus();
  assert.equal(missingTip.children[2].textContent,"Estimated visitors: Not available");
});

test("guide impression and photo-click conversion uses only newly measured interactions",async()=>{
  const counters={pageViews:70,trackedViews:6,galleryViews:2,photoClicks:1,priceClicks:1,portfolioClicks:1,photoCTR:.5};
  const range={start:"2026-12-01",end:"2026-12-04",granularity:"day",daily:[]};
  const probe=async headshotFunnel=>(await chartTest({...range,headshotFunnel})).reportElements.get("headshot-funnel-rows").children.map(row=>row.children.map(td=>td.textContent));
  const rows=Object.fromEntries(await probe(counters));
  assert.equal(rows["English guide page views (includes earlier views)"],"70");
  assert.equal(rows["Visits that saw a gallery photo"],"2");
  assert.equal(rows["Photo click-through rate"],"50%");
  const old=Object.fromEntries(await probe({pageViews:70,trackedViews:0,galleryViews:0,photoClicks:0,priceClicks:0,portfolioClicks:0,photoCTR:null}));
  assert.equal(old["Guide opens with gallery tracking"],"—");
  assert.equal(old["Photo click-through rate"],"—");
});
