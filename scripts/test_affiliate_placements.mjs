import fs from "node:fs";
import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
const root=process.env.SITE_DIR;if(!root)throw Error("Set SITE_DIR");
const source=fs.readFileSync(root+"/assets/analytics.js","utf8");
const track=source.split("  // Count genuine affiliate CTA activations only after analytics opt-in.")[1].split("  function reconcile() {")[0];
const chooser=fs.readFileSync(root+"/assets/cj-jalbum-market.js","utf8");
const jurl="https://www.tkqlhce.com/click-101970860-13320651",nurl="https://www.anrdoezrs.net/click-101970860-17262576";
const portfolio="/guides/headshots-cvs-and-showreels.html",nord="/guides/protect-your-online-identity-as-an-actor.html";
const locales=["","/de","/fr","/es","/it","/uk","/ja","/ko","/zh-cn"];
function mock({active=true,consent="allow",webdriver=false,pathname="/de"+portfolio}={}){
 const events=[],listeners={};
 class El{
  constructor(affiliate,placement,href=null){this.dataset={affiliate,placement,market:""};this.href=href;}
  closest(){return this;} getAttribute(){return this.href;}
  setAttribute(k,v){assert.equal(k,"href");this.href=v;} removeAttribute(){this.href=null;}
 }
 const links=[new El("jalbum","portfolio-inline"),new El("jalbum","portfolio-end")];
 const slots=links.map(link=>({hidden:true,querySelector:()=>link}));
 const picker={value:"US",addEventListener:(e,f)=>listeners.change=f},unavailable={hidden:false};
 const rootNode={querySelector:s=>s==="[data-jalbum-country]"?picker:s==="[data-jalbum-unavailable]"?unavailable:undefined};
 const slotsBySelector={'[data-jalbum-slot="portfolio-inline"]':slots[0],'[data-jalbum-slot="portfolio-end"]':slots[1]};
 const document={documentElement:{lang:"de"},querySelector:s=>s==="[data-jalbum-picker]"?rootNode:s==="[data-jalbum-country]"?picker:slotsBySelector[s],querySelectorAll:s=>s==="[data-jalbum-slot]"?slots:[],addEventListener:(event,f)=>listeners[event]=f};
 const ctx=vm.createContext({document,active,inPageChoice:undefined,choice:()=>consent,window:{gtag:(...args)=>events.push(args)},location:{pathname},navigator:{webdriver},Element:El});
 vm.runInContext(chooser,ctx);vm.runInContext(track,ctx);
 return {El,links,slots,picker,events,select:x=>{picker.value=x;listeners.change();},click:(target,type="click",button=0,isTrusted=true)=>listeners[type]({target,type,button,isTrusted})};
}
test("Every actual locale has early and late approved placements; initial portfolio links have no href",()=>{
 for(const pre of locales){
  const n=fs.readFileSync(root+pre+nord,"utf8"), j=fs.readFileSync(root+pre+portfolio,"utf8");
  assert.equal([...n.matchAll(/data-affiliate="nordpass"/g)].length,2);
  assert.equal([...n.matchAll(/data-placement="article-end"/g)].length,1);
  assert.equal([...n.matchAll(/data-placement="article-inline"/g)].length,1);
  const content=n.slice(n.indexOf('<div class="content">'));
  assert.equal([...content.slice(0,content.indexOf('<section class="affiliate-card"')).matchAll(/<\/p>/g)].length,3);
  assert.equal([...j.matchAll(/data-jalbum-country/g)].length,1);
  assert.equal([...j.matchAll(/data-jalbum-slot=/g)].length,2);
  assert.match(j,/<\/ol>\s*<aside class="side" data-jalbum-picker/);
  assert.equal(j.includes(jurl),false);
  assert.match(j,/data-jalbum-slot="portfolio-end" hidden/);
  assert.match(j,/data-jalbum-slot="portfolio-inline" hidden/);
  assert.equal([...j.matchAll(/data-affiliate="jalbum"/g)].length,2);
 }
});
test("One country selector gates both jAlbum placements; no link or analytics when ineligible",()=>{
 const m=mock();assert.equal(m.picker.value,"");
 for(const link of m.links)assert.equal(link.href,null);
 for(const market of ["GB","DE","FR","ES","IT","JP","KR","CN","UA","US","CA"]){
  m.select(market);
  for(const [i,link] of m.links.entries()){
   assert.equal(link.href,jurl);assert.equal(link.dataset.market,market);assert.equal(m.slots[i].hidden,false);
   m.click(link);assert.equal(m.events.at(-1)[2].placement,i?"portfolio-end":"portfolio-inline");
  }
 }
 assert.equal(m.events.length,22);
 for(const market of ["","OTHER","RU","ZZ"]){m.select(market);for(const [i,link] of m.links.entries()){assert.equal(link.href,null);assert.equal(m.slots[i].hidden,true);m.click(link);}}
 assert.equal(m.events.length,22);
 m.select("GB");m.slots[1].hidden=true;m.click(m.links[1]);assert.equal(m.events.length,22);
 m.links[0].href="https://example.org";m.click(m.links[0]);assert.equal(m.events.length,22);
});
test("NordPass early and late event placement is precise; no unconsented, synthetic or off-route clicks",()=>{
 for(const pre of locales){
  const m=mock({pathname:pre+nord});
  for(const placement of ["article-inline","article-end"]){
   const link=new m.El("nordpass",placement,nurl);
   m.click(link);assert.equal(m.events.at(-1)[2].placement,placement);
   m.click(link,"click",0,false);m.click(link,"auxclick",2);
  }
  m.click(new m.El("nordpass","wrong",nurl));assert.equal(m.events.length,2);
 }
 for(const opts of [{active:false},{consent:"reject"},{webdriver:true},{pathname:"/"}]){
  const m=mock({pathname:nord,...opts});m.click(new m.El("nordpass","article-end",nurl));assert.equal(m.events.length,0);
 }
});

