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
test("NordPass and jAlbum are retired, independent guides remain intact",()=>{
 for(const pre of locales){
  const n=fs.readFileSync(root+pre+nord,"utf8"), j=fs.readFileSync(root+pre+portfolio,"utf8");
  assert.ok(!/NordPass|data-affiliate="nordpass"|affiliate-banner-link|class="affiliate-disclosure"/.test(n),pre);
  assert.ok(!n.includes(nurl),pre);
  assert.ok(n.includes("Equity"),pre);
  assert.ok(!/jalbum|13320651|11039199/i.test(j),pre);
  const a=fs.readFileSync(root+pre+"/agents/index.html","utf8");
  assert.ok(!/jalbum|13320651|11039199|data-cj-market-banner/i.test(a),pre);
  assert.ok((a.match(/<a\b[^>]*href=/g)||[]).length>10,pre+" agency directory links");
  assert.ok((j.match(/<a\b[^>]*href=/g)||[]).length>5,pre+" guide links");
  assert.ok(!j.includes(jurl),pre);
 }
 assert.ok(!/jalbum|13320651|11039199|nordpass/i.test(track)&&!track.includes(jurl)&&!track.includes(nurl),"retired or old paused links must not be allowlisted");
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
test("Retired NordPass clicks never generate affiliate events",()=>{
 for(const pre of locales){
  const m=mock({pathname:pre+nord});
  m.click(new m.El("article-banner"));m.click(new m.El("article-inline"));
  assert.equal(m.events.length,0,pre);
 }
});


test("All reviewed market placements use inert templates, original creatives, and eligible routes",()=>{
 const expected={
  "/guides/headshots-cvs-and-showreels.html":["wondershare","GB","89747aef2d7268ea304283bcc17b9f4e8802da35bd4f1fb7e50b079f9c1c3c47","wondershare-pdf-privacy-17234742.png"],
  "/share-your-news/":["pressrelease","GB,US,CA","05bc071b8d33c43f6a6ae7a9fd9b5dd9791d39727c195073f6649eb4b1ed686e","pressrelease-10754734.jpg"],
  "/guides/self-tape-editing-and-compression.html":["corel","US,CA","989c5411348d8a1e4ea024c428e4112a9d949f13e21bb8dcc15b78641683ae9d","corel-10726054.jpg"],
  "/casting-opportunities/":["corel","US,CA","989c5411348d8a1e4ea024c428e4112a9d949f13e21bb8dcc15b78641683ae9d","corel-10726054.jpg"],
 };
 let count=0;
 for(const pre of locales)for(const [route,[name,countries,sha,file]] of Object.entries(expected)){
  if(pre&&route==="/share-your-news/")continue;
  const raw=fs.readFileSync(root+pre+route+(route.endsWith("/")?"index.html":""),"utf8");
  const tags=raw.match(/<div class="cj-market-banner"[^>]*>\s*<template>[\s\S]*?<\/template><\/div>/g);
  assert.equal(tags?.length,route==="/guides/self-tape-editing-and-compression.html"?2:1,pre+route);
  if(tags.length===2){
   const filmora=tags[1];assert.ok(filmora.includes('data-cj-market-banner="filmora"')&&filmora.includes('data-cj-countries="GB"')&&filmora.includes('data-cj-expires="2027-01-26T00:00:00Z"'));
   assert.ok(filmora.includes('data-cj-href="https://www.anrdoezrs.net/click-101970860-17372586"')&&filmora.includes('width="600" height="448"'));
   assert.equal(createHash("sha256").update(fs.readFileSync(root+"/assets/affiliate/filmora16-17372586.png")).digest("hex"),"c2880d9781a6d31768d3b6e33dcdcfa6af37f9f6555563dedcb192b92e89e7c1");
  }
  assert.ok(tags[0].includes('data-cj-market-banner="'+name+'"'),pre+route);
  assert.ok(tags[0].includes('data-cj-countries="'+countries+'"'),pre+route);
  assert.ok(tags[0].includes(' hidden>'),pre+route);
  assert.ok(tags[0].includes('data-cj-href=')&&!/<a\b[^>]*\shref=/.test(tags[0]),pre+route);
  assert.ok(!/cj-context|cj-disclosure|<p\b/.test(tags[0])&&tags[0].includes('/assets/affiliate/'+file),pre+route);
  assert.match(tags[0],/<template><a[^>]*><img[^>]*><\/a><\/template>/,pre+route+' only original creative inside ad template');
  assert.equal(createHash("sha256").update(fs.readFileSync(root+"/assets/affiliate/"+file)).digest("hex"),sha);
  assert.ok(raw.includes('/assets/cj-market-banners.js'),pre+route);
  if(name==="wondershare"){
   const exact="https://www.anrdoezrs.net/click-101970860-17234742";
   assert.ok(tags[0].includes('data-cj-href="'+exact+'"'),pre+route);
   assert.ok(tags[0].includes('width="300" height="250"'),pre+route);
   assert.ok(/<\/ol>\s*<div class="cj-market-banner"[^>]*data-cj-market-banner="wondershare"/.test(raw),pre+route+" placement follows five ordered steps");
   assert.ok(track.includes(exact),pre+route+" exact link in analytics");
   assert.ok(raw.includes(pre+"/headshots/"),pre+route+" independent headshot guide link retained in static state");
  }
  count++;
 }
 assert.equal(count,28);
 for(const pre of locales)assert.ok(fs.readFileSync(root+pre+"/privacy/index.html","utf8").includes('data-cj-privacy="true"'));
});

test("Withdrawn Ugreen placement and all associated copy are absent in every self-tape edition",()=>{
 for(const pre of locales){
  const raw=fs.readFileSync(root+pre+"/guides/self-tapes-that-work.html","utf8");
  assert.ok(!/ugreen|17304223|cj-market-banner|cj-context|cj-disclosure|charge your phone before filming/i.test(raw),pre);
  assert.ok(raw.includes("spotlight.com"),pre+" existing independent source retained");
  assert.ok(/<ol>[\s\S]*?<\/ol>\s*<h2/.test(raw),pre+" uninterrupted original workflow");
 }
 assert.ok(!/ugreen|17304223/i.test(track));
 assert.ok(!fs.existsSync(root+"/assets/affiliate/ugreen-nexode-pro-10000mah.png"));
});
