import assert from "node:assert/strict";
import vm from "node:vm";
import test from "node:test";
import { CLIENT, DASHBOARD } from "./dashboard.js";

test("stats refresh preserves the selected dates and doesn't poll a hidden tab",async()=>{
  const elements=new Map(), docEvents={}, winEvents={}, calls=[];
  const element=()=>({
    listeners:{}, value:"",textContent:"",disabled:false,hidden:false,style:{},
    addEventListener(name,fn){this.listeners[name]=fn;},
    replaceChildren(){},append(){},
  });
  const get=id=>{if(!elements.has(id))elements.set(id,element());return elements.get(id);};
  let now=Date.parse("2026-12-04T02:15:00Z");
  class Clock extends Date { static now(){return now;} }
  const document={hidden:false,getElementById:get,createElement:element,addEventListener(name,fn){docEvents[name]=fn;}};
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
});

async function chartTest(data){
  const elements=new Map();
  function el(kind){return {kind,attrs:{},children:[],listeners:{},value:"",textContent:"",style:{},
    addEventListener(name,fn){this.listeners[name]=fn;},setAttribute(name,value){this.attrs[name]=value;},
    replaceChildren(){this.children=[];},append(...items){this.children.push(...items);} };}
  const get=id=>{if(!elements.has(id))elements.set(id,el(id));return elements.get(id);};
  get("period").value="30";
  const obj={overview:{views:1,visitor_days:1},actions:[],pages:[],referrers:[],countries:[],devices:[],browsers:[],systems:[],channels:[],engines:[],terms:[],...data};
  const document={getElementById:get,createElement:el,createElementNS:(_,kind)=>el(kind),addEventListener(){}};
  vm.runInNewContext(CLIENT,{document,window:{addEventListener(){}},URLSearchParams,fetch:async()=>({ok:true,status:200,json:async()=>obj})});
  await new Promise(setImmediate);
  return get("trend");
}
test("a lone nonzero day occupies one narrow, dated bar within the whole selected period",async()=>{
  const t=await chartTest({start:"2026-11-05",end:"2026-12-04",granularity:"day",daily:[{label:"2026-12-04",value:1}]});
  const [svg,caption]=t.children;
  const bars=svg.children.filter(n=>n.kind==="rect");
  assert.equal(bars.length,1);
  assert.ok(Number(bars[0].attrs.width)<22);
  assert.ok(Number(bars[0].attrs.x)>730);
  assert.equal(bars[0].children[0].textContent,"4 Dec 2026: 1 pageview");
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
