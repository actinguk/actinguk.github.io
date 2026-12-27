import fs from "node:fs";
import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
const site=process.env.SITE_DIR;if(!site)throw Error("Set SITE_DIR to the built site");
const chooser=fs.readFileSync(site+"/assets/cj-jalbum-market.js","utf8");
const source=fs.readFileSync(site+"/assets/analytics.js","utf8");
const track=source.split("  // Count genuine affiliate CTA activations only after analytics opt-in.")[1].split("  function reconcile() {")[0];
const href="https://www.tkqlhce.com/click-101970860-13320651";
function mock(opts={}){
 let {active=true,consent="allow",webdriver=false,pathname="/de/guides/headshots-cvs-and-showreels.html"}=opts;
 const events=[],listeners={};
 class El {constructor(){this.dataset={affiliate:"jalbum",placement:"portfolio-inline",market:""};this.href=null;} closest(){return this;} getAttribute(){return this.href;} setAttribute(k,v){assert.equal(k,"href");this.href=v;} removeAttribute(){this.href=null;}}
 const link=new El(),picker={value:"JP",addEventListener:(e,f)=>listeners.change=f};
 const eligible={hidden:false,querySelector:()=>link},unavailable={hidden:false};
 const selectors={"[data-jalbum-country]":picker,"[data-jalbum-eligible]":eligible,"[data-jalbum-unavailable]":unavailable};
 const root={querySelector:s=>selectors[s]};
 const document={documentElement:{lang:"de"},querySelector:s=>s==="[data-jalbum-picker]"?root:selectors[s],addEventListener:(e,f)=>listeners[e]=f};
 const window={gtag:(...args)=>events.push(args)};
 const ctx=vm.createContext({active,inPageChoice:undefined,choice:()=>consent,document,window,Element:El,navigator:{webdriver},location:{pathname}});
 vm.runInContext(chooser,ctx);vm.runInContext(track,ctx);
 return {link,picker,eligible,unavailable,events,select:x=>{picker.value=x;listeners.change();},click:(isTrusted=true,type="click",button=0)=>listeners[type]({target:link,isTrusted,type,button})};
}
test("initial blank, no href; supported selected country reveals exact link; reset/unsupported hide",()=>{
 const m=mock();assert.equal(m.picker.value,"");assert.equal(m.link.href,null);assert.equal(m.eligible.hidden,true);
 for(const c of ["GB","DE","FR","ES","IT","JP","KR","CN","UA","US","CA"]){m.select(c);assert.equal(m.link.href,href);assert.equal(m.link.dataset.market,c);assert.equal(m.eligible.hidden,false);}
 for(const c of ["","OTHER","RU","ZZ"]){m.select(c);assert.equal(m.link.href,null);assert.equal(m.link.dataset.market,"");assert.equal(m.eligible.hidden,true);}
});
test("actual event only on precise selected market, exact route/href and analytics consent",()=>{
 const m=mock();m.click();assert.equal(m.events.length,0);m.select("JP");m.click();assert.equal(m.events.length,1);assert.equal(m.events[0][2].market,"JP");m.click(false);m.click(true,"auxclick",2);assert.equal(m.events.length,1);
 m.picker.value="OTHER";m.click();assert.equal(m.events.length,1);
 m.select("DE");m.link.href="https://example.org";m.click();assert.equal(m.events.length,1);
 for(const opts of [{consent:"reject"},{active:false},{webdriver:true},{pathname:"/de/guides/self-tapes-that-work.html"}]){const n=mock(opts);n.select("DE");n.click();assert.equal(n.events.length,0);}
});

