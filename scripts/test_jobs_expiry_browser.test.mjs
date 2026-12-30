import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';
const src = fs.readFileSync(new URL('../assets/jobs-expiry.js', import.meta.url), 'utf8');
const expires = (value) => ({
  isConnected: true,
  getAttribute: () => value,
  remove() { this.isConnected = false; }
});
function harness(start, nodes) {
  let now = Date.parse(start), delay = null, pending = null;
  const listeners = {};
  const document = {
    getElementById: () => null,
    querySelector: () => null,
    querySelectorAll: (selector) => {
      assert.equal(selector, 'article[data-job-expires]');
      return nodes;
    },
    addEventListener: (name, cb) => { listeners[name] = cb; }
  };
  const window = { addEventListener: (name, cb) => { listeners[name] = cb; }};
  vm.runInNewContext(src, {document, window, Date: {now: () => now, parse: Date.parse},
    setTimeout: (cb, n) => { delay = n; pending = cb; return 1; },
    clearTimeout: () => { pending = null; delay = null; }
  });
  return { delay: () => delay, advance: (iso, event) => { now = Date.parse(iso); (event ? listeners[event] : pending)(); }};
}

test('removes expired cards at the exact instant, both on load and while page is open', () => {
  const already = expires('2026-12-13T21:00:00Z');
  const next = expires('2026-12-13T22:00:00Z');
  const later = expires('2026-12-14T10:00:00Z');
  const h = harness('2026-12-13T21:59:59Z', [already, next, later]);
  assert.equal(already.isConnected, false);
  assert.equal(next.isConnected, true);
  assert.equal(h.delay(), 1000);
  h.advance('2026-12-13T22:00:00Z');
  assert.equal(next.isConnected, false);
  assert.equal(later.isConnected, true);
  h.advance('2026-12-14T10:00:01Z', 'visibilitychange');
  assert.equal(later.isConnected, false);
  assert.equal(h.delay(), null);
});

test('browser cold-return rescan and timer overflow protection', () => {
  const far = expires('2027-02-19T00:00:00Z');
  const h = harness('2026-12-13T00:00:00Z', [far]);
  assert.equal(h.delay(), 2147483647);
  h.advance('2027-02-20T00:00:00Z', 'pageshow');
  assert.equal(far.isConnected, false);
});


// Voice desk shares exact expiry timing and accessible mode/type selectors.
test('voice filter and live expiry use shared cutoff without offering stale options', () => {
  const createCard=(mode,cutoff)=>{
    const fields={'data-job-expires':cutoff,'data-voice-mode':mode,'data-voice-type':'narration','data-voice-experience':'open','data-voice-role-count':mode==='remote'?'3':'2'};
    return {isConnected:true,hidden:false,getAttribute:k=>fields[k],remove(){this.isConnected=false;}};
  };
  const a=createCard('remote','2027-01-02T10:00:00Z');
  const b=createCard('studio','2027-01-02T10:01:00Z');
  const cards=[a,b], handlers={}, docEvents={};
  const label={hidden:false};
  const options=['all','remote','studio'].map(value=>({value,disabled:false}));
  const select={value:'all',options, getAttribute:()=> 'mode',
       closest:()=>label, get selectedOptions(){return options.filter(o=>o.value===this.value);},
       addEventListener:(k,cb)=>handlers[k]=cb};
  const counter={textContent:''},roleCounter={textContent:''},empty={hidden:false},status={querySelector:q=>q==='[data-voice-count]'?counter:roleCounter};
  const voiceBoard={querySelectorAll:()=>cards.filter(x=>x.isConnected)};
  const voiceBar={hidden:true,querySelectorAll:()=>[select]};
  let now=Date.parse('2027-01-02T09:59:59Z'),pending;
  const document={
    getElementById:id=>({'voice-job-grid':voiceBoard,'voice-filter-empty':empty,'voice-job-count':status}[id]??null),
    querySelector:s=>s==='[data-voice-filters]'?voiceBar:null,
    querySelectorAll:()=>cards,
    addEventListener:(k,cb)=>docEvents[k]=cb
  };
  const window={addEventListener:(k,cb)=>docEvents[k]=cb};
  vm.runInNewContext(src,{document,window,Date:{now:()=>now,parse:Date.parse},
    setTimeout:cb=>{pending=cb;return 1;},clearTimeout:()=>{pending=null;}});
  assert.equal(voiceBar.hidden,false);assert.equal(counter.textContent,'2');assert.equal(roleCounter.textContent,'5');
  select.value='remote';handlers.change();
  assert.equal(a.hidden,false);assert.equal(b.hidden,true);assert.equal(counter.textContent,'1');assert.equal(roleCounter.textContent,'3');
  now=Date.parse('2027-01-02T10:00:00Z');pending();
  assert.equal(a.isConnected,false);assert.equal(select.value,'all');assert.equal(voiceBar.hidden,true);
  assert.equal(b.hidden,false);assert.equal(counter.textContent,'1');assert.equal(roleCounter.textContent,'2');assert.equal(empty.hidden,true);
  now=Date.parse('2027-01-02T10:01:00Z');pending();
  assert.equal(counter.textContent,'0');assert.equal(roleCounter.textContent,'0');assert.equal(empty.hidden,false);
});

test('closing48 is a casting-only filter for real UTC deadlines, updates on entry and expiry', () => {
  const origin='2027-07-04T10:00:00Z';
  const card=(kind,cutoff,closing)=>{
    const fields={'data-job-kind':kind,'data-job-expires':cutoff,'data-job-closing':closing?'true':null};
    return {isConnected:true,hidden:false,getAttribute:k=>fields[k]??null,remove(){this.isConnected=false;}};
  };
  const boundary=card('casting','2027-07-06T10:00:00Z',true);
  const future=card('casting','2027-07-06T10:00:01Z',true);
  const soon=card('casting','2027-07-04T11:00:00Z',true);
  const stale=card('casting',origin,true);
  const rolling=card('casting','2027-07-05T10:00:00Z',false);
  const offstage=card('job','2027-07-05T10:00:00Z',true);
  const undated=card('casting',null,false);
  const outside=card('casting','2027-07-04T10:30:00Z',true);
  const cards=[boundary,future,soon,stale,rolling,offstage,undated];
  const filters=['paid','casting','job','closing48'];
  const handlers={}, events={};
  const buttons=filters.map(f=>({pressed:null,getAttribute:()=>f,setAttribute(k,v){assert.equal(k,'aria-pressed');this.pressed=v;},addEventListener:(k,cb)=>handlers[f]=cb}));
  const counts=filters.map(f=>({textContent:'',getAttribute:()=>f}));
  const board={querySelectorAll:()=>cards.filter(c=>c.isConnected),contains:card=>cards.includes(card)};
  const bar={hidden:true,querySelectorAll:()=>buttons};
  const empty={hidden:false};
  const document={getElementById:id=>({'paid-opportunity-grid':board,'paid-filter-empty':empty}[id]??null),querySelector:s=>s==='[data-job-filters]'?bar:null,
    querySelectorAll:s=>s==='article[data-job-expires]'?[...cards.filter(c=>c.getAttribute('data-job-expires')),outside]:counts,
    addEventListener:(event,cb)=>events[event]=cb};
  const window={addEventListener:(event,cb)=>events[event]=cb};
  let now=Date.parse(origin),pending=null,delay=null;
  vm.runInNewContext(src,{document,window,Date:{now:()=>now,parse:Date.parse},setTimeout:(cb,n)=>{pending=cb;delay=n;return 1;},clearTimeout:()=>{pending=null;delay=null;}});
  const visible=()=>cards.filter(c=>c.isConnected&&!c.hidden);
  assert.equal(stale.isConnected,false);
  assert.deepEqual(visible(),[boundary,future,soon,rolling,offstage,undated]);
  assert.equal(buttons[0].pressed,'true');assert.equal(counts[3].textContent,'2');assert.equal(delay,1000);
  handlers.closing48();assert.equal(buttons[3].pressed,'true');assert.deepEqual(visible(),[boundary,soon]);
  assert.equal(empty.hidden,true);assert.equal(delay,1000);
  now+=1000;pending();assert.deepEqual(visible(),[boundary,future,soon]);assert.equal(counts[3].textContent,'3');
  now=Date.parse('2027-07-04T12:00:00+01:00');events.visibilitychange();
  assert.deepEqual(visible(),[boundary,future]);assert.equal(counts[3].textContent,'2');
  handlers.job();assert.deepEqual(visible(),[offstage]);assert.equal(buttons[2].pressed,'true');
  handlers.casting();assert.deepEqual(visible(),[boundary,future,rolling,undated]);
  handlers.closing48();now=Date.parse('2027-07-06T10:00:01Z');events.pageshow();
  assert.deepEqual(visible(),[]);assert.equal(counts[3].textContent,'0');assert.equal(empty.hidden,false);
  handlers.paid();assert.deepEqual(visible(),[undated]);
});
