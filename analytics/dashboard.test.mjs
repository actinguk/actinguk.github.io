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
