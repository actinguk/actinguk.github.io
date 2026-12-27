import fs from "node:fs";
import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
const root=process.env.SITE_DIR;if(!root)throw Error("Set SITE_DIR");
const source=fs.readFileSync(root+"/assets/analytics.js","utf8");
const track=source.split("  // Count genuine affiliate CTA activations only after analytics opt-in.")[1].split("  function reconcile() {")[0];
const jurl="https://www.tkqlhce.com/click-101970860-13320651",nurl="https://www.anrdoezrs.net/click-101970860-17262576";
const portfolio="/guides/headshots-cvs-and-showreels.html",nord="/guides/protect-your-online-identity-as-an-actor.html";
const locales=["","/de","/fr","/es","/it","/uk","/ja","/ko","/zh-cn"];
test("No gated offer or country selector; every Nordic offer is one compact direct CTA",()=>{
 for(const pre of locales){
  const n=fs.readFileSync(root+pre+nord,"utf8"), j=fs.readFileSync(root+pre+portfolio,"utf8");
  const card=n.match(/<section class="affiliate-card affiliate-compact"[^>]*>([\s\S]*?)<\/section>/)?.[1];
  assert.ok(card,pre);
  assert.equal([...card.matchAll(/<p>/g)].length,1);
  assert.equal([...card.matchAll(/<a\b/g)].length,1);
  assert.ok(card.replace(/<[^>]*>/g,"").length<=190,pre);
  assert.ok(!/<select\b|<input\b|<form\b/i.test(card),pre);
  assert.match(card,/class="affiliate-label"/);assert.match(card,/rel="sponsored noopener noreferrer"/);
  assert.equal([...n.matchAll(/data-affiliate="nordpass"/g)].length,2);
  assert.equal([...n.matchAll(/data-placement="article-end"/g)].length,1);
  assert.equal([...n.matchAll(/data-placement="article-inline"/g)].length,1);
  const content=n.slice(n.indexOf('<div class="content">'));
  assert.equal([...content.slice(0,content.indexOf('<section class="affiliate-card affiliate-compact"')).matchAll(/<\/p>/g)].length,3);
  assert.ok(!/data-jalbum-|data-affiliate="jalbum"|cj-jalbum-market\.js|jAlbum/.test(j),pre);
  assert.ok(!j.includes(jurl),pre);
 }
 assert.ok(!track.includes(jurl),"paused affiliate link must not be allowlisted");
});
function mock({active=true,consent="allow",webdriver=false,pathname=nord}={}){
 const events=[],listeners={};
 class El{constructor(placement,href=nurl){this.dataset={affiliate:"nordpass",placement,market:""};this.href=href;}closest(){return this;}getAttribute(){return this.href;}}
 const document={documentElement:{lang:"en"},querySelector:()=>null,addEventListener:(event,f)=>listeners[event]=f};
 const ctx=vm.createContext({document,active,inPageChoice:undefined,choice:()=>consent,window:{gtag:(...args)=>events.push(args)},location:{pathname},navigator:{webdriver},Element:El});
 vm.runInContext(track,ctx);
 return {El,events,click:(target,type="click",button=0,isTrusted=true)=>listeners[type]({target,type,button,isTrusted})};
}
test("NordPass early and late event attribution only for genuine consented clicks",()=>{
 for(const pre of locales){
  const m=mock({pathname:pre+nord});
  for(const placement of ["article-inline","article-end"]){
   const link=new m.El(placement);m.click(link);assert.equal(m.events.at(-1)[2].placement,placement);
   m.click(link,"click",0,false);m.click(link,"auxclick",2);
  }
  m.click(new m.El("wrong"));m.click(new m.El("article-inline","https://example.com"));assert.equal(m.events.length,2);
 }
 for(const opts of [{active:false},{consent:"reject"},{webdriver:true},{pathname:"/"}]){const m=mock(opts);m.click(new m.El("article-end"));assert.equal(m.events.length,0);}
});
