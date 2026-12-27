import fs from "node:fs";
import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
import {createHash} from "node:crypto";
const root=process.env.SITE_DIR;if(!root)throw Error("Set SITE_DIR");
const source=fs.readFileSync(root+"/assets/analytics.js","utf8");
const track=source.split("  // Count genuine affiliate CTA activations only after analytics opt-in.")[1].split("  function reconcile() {")[0];
const jurl="https://www.tkqlhce.com/click-101970860-13320651",nurl="https://www.anrdoezrs.net/click-101970860-17262576";
const portfolio="/guides/headshots-cvs-and-showreels.html",nord="/guides/protect-your-online-identity-as-an-actor.html";
const locales=["","/de","/fr","/es","/it","/uk","/ja","/ko","/zh-cn"];
test("Original official banners match the reviewed binary hashes",()=>{
 const manifest=JSON.parse(fs.readFileSync(root+"/assets/affiliate/nordpass-creatives.json","utf8"));
 assert.equal(Object.keys(manifest.sha256).length,5);
 for(const [locale,sha] of Object.entries(manifest.sha256)){
  const png=fs.readFileSync(root+"/assets/affiliate/nordpass-generic-"+locale+"-1200x628.png");
  assert.equal(createHash("sha256").update(png).digest("hex"),sha);
  assert.equal(png.readUInt32BE(16),1200);assert.equal(png.readUInt32BE(20),628);
 }
});
test("One official banner, plain copy, upfront disclosure, no competing links",()=>{
 for(const pre of locales){
  const n=fs.readFileSync(root+pre+nord,"utf8"), j=fs.readFileSync(root+pre+portfolio,"utf8");
  const link=n.match(/<a class="affiliate-banner-link"[^>]*><img[^>]*><\/a>/)?.[0];
  assert.ok(!/href="https:\/\/www\.(?:ncsc\.gov\.uk|equity\.org\.uk)\//.test(n),pre);
  assert.ok(n.includes("Equity"),pre);
  const main=n.match(/<main\b[^>]*>([\s\S]*?)<\/main>/)?.[1];
  assert.ok(main,pre);
  const article=main.replace(/<nav\b[^>]*>[\s\S]*?<\/nav>/g,"");
  assert.equal([...article.matchAll(/<a\b[^>]*href=/g)].length,1,pre);
  const locale=["/de","/es","/fr","/it"].includes(pre)?pre.slice(1):"en";
  assert.ok(link?.includes("/assets/affiliate/nordpass-generic-"+locale+"-1200x628.png"),pre);
  assert.ok(n.includes("NordPass")&&!n.includes("affiliate-inline-link"),pre);
  assert.ok(link,pre);assert.ok(link.includes(nurl),pre);assert.match(link,/rel="sponsored noopener noreferrer"/);
  const disclosure=n.match(/<p class="affiliate-disclosure">[^<]+<\/p>/)?.[0];assert.ok(disclosure&&n.indexOf(disclosure)<n.indexOf(link),pre);
  assert.ok(!/class="affiliate-card|class="affiliate-end-link|<select\b/.test(n),pre);
  assert.equal([...n.matchAll(/data-affiliate="nordpass"/g)].length,1);
  assert.equal([...n.matchAll(/data-placement="article-banner"/g)].length,1);
  assert.ok(!/data-jalbum-|data-affiliate="jalbum"|cj-jalbum-market\.js|jAlbum/.test(j),pre);
  assert.ok(!j.includes(jurl),pre);
 }
 assert.ok(!track.includes(jurl),"paused affiliate link must not be allowlisted");
});
// Guard all current/future monetised article bodies, not just this offer.
function walk(dir){
 return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(dir+"/"+e.name):e.name.endsWith(".html")?[dir+"/"+e.name]:[]);
}
test("Monetised pages have no competing non-navigation links",()=>{
 for(const file of walk(root)){
  const raw=fs.readFileSync(file,"utf8");
  if(!/<a\b[^>]*data-affiliate=/.test(raw))continue;
  const main=raw.match(/<main\b[^>]*>([\s\S]*?)<\/main>/)?.[1];
  assert.ok(main,file);
  const body=main.replace(/<nav\b[^>]*>[\s\S]*?<\/nav>/g,"");
  for(const a of body.matchAll(/<a\b[^>]*href=[^>]*>/g)){
   assert.match(a[0],/data-affiliate=/,file+": "+a[0]);
   assert.match(a[0],/rel="[^"]*\bsponsored\b/,file);
  }
 }
});
function mock({active=true,consent="allow",webdriver=false,pathname=nord}={}){
 const events=[],listeners={};
 class El{constructor(placement,href=nurl){this.dataset={affiliate:"nordpass",placement,market:""};this.href=href;}closest(){return this;}getAttribute(){return this.href;}}
 const document={documentElement:{lang:"en"},querySelector:()=>null,addEventListener:(event,f)=>listeners[event]=f};
 const ctx=vm.createContext({document,active,inPageChoice:undefined,choice:()=>consent,window:{gtag:(...args)=>events.push(args)},location:{pathname},navigator:{webdriver},Element:El});
 vm.runInContext(track,ctx);
 return {El,events,click:(target,type="click",button=0,isTrusted=true)=>listeners[type]({target,type,button,isTrusted})};
}
test("NordPass event attribution only for genuine consented banner clicks",()=>{
 for(const pre of locales){
  const m=mock({pathname:pre+nord});const link=new m.El("article-banner");m.click(link);assert.equal(m.events.at(-1)[2].placement,"article-banner");
  const imageChild=new m.El("not-a-link");imageChild.closest=()=>link;m.click(imageChild);assert.equal(m.events.length,2);
  m.click(link,"click",0,false);m.click(link,"auxclick",2);m.click(new m.El("article-end"));m.click(new m.El("wrong"));m.click(new m.El("article-banner","https://example.com"));assert.equal(m.events.length,2);
 }
 for(const opts of [{active:false},{consent:"reject"},{webdriver:true},{pathname:"/"}]){const m=mock(opts);m.click(new m.El("article-banner"));assert.equal(m.events.length,0);}
});
