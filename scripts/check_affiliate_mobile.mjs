import {chromium} from "playwright";
import assert from "node:assert/strict";
const base=process.env.SITE_BASE;if(!base)throw Error("Set SITE_BASE");
const browser=await chromium.launch({headless:true});
try{
 for(const width of [390,1280]) for(const lang of ["","/de","/fr","/es","/it","/ja","/ko","/uk","/zh-cn"]){
  const page=await browser.newPage({viewport:{width,height:844},deviceScaleFactor:1,isMobile:width===390,hasTouch:width===390});
  await page.route("**/*",r=>r.request().url().startsWith(base+"/")?r.continue():r.abort());
  await page.goto(base+lang+"/guides/protect-your-online-identity-as-an-actor.html",{waitUntil:"domcontentloaded"});
  const reject=page.getByText("Continue without accepting",{exact:true});
  await reject.waitFor({state:"visible",timeout:10000});await reject.click();
  await page.evaluate(()=>document.fonts.ready);
  assert.equal(await page.locator('[data-affiliate="nordpass"],.affiliate-banner-link,.affiliate-disclosure,.affiliate-card').count(),0,lang);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+3));
  if(process.env.AFFILIATE_SCREENSHOTS){
    const name=process.env.AFFILIATE_SCREENSHOTS+"/"+(lang.slice(1)||"en")+"-"+width;
    await page.screenshot({path:name+"-header.png"});
  }
  await page.goto(base+lang+"/guides/headshots-cvs-and-showreels.html",{waitUntil:"domcontentloaded"});
  assert.equal(await page.locator('[data-jalbum-picker],[data-affiliate="jalbum"]').count(),0);
  await page.goto(base+lang+"/agents/",{waitUntil:"domcontentloaded"});
  assert.equal(await page.locator('[data-cj-market-banner],[data-affiliate="jalbum"]').count(),0);
  assert.ok(await page.locator("main a[href]").count()>5);
  await page.goto(base+lang+"/guides/self-tapes-that-work.html",{waitUntil:"domcontentloaded"});
  assert.equal(await page.locator('[data-cj-market-banner],.cj-context,.cj-disclosure,.affiliate-banner-link').count(),0,lang+" self-tape guide has no ad block");
  assert.ok(await page.locator('main a[href*="spotlight.com"]').count()>=1);
  const next=page.locator("main .content ol + h2"); assert.equal(await next.count(),1,lang+" original workflow restored");
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+3));
  if(process.env.AFFILIATE_SCREENSHOTS){
    await next.evaluate(e=>e.scrollIntoView({block:"center",behavior:"instant"}));
    await page.screenshot({path:process.env.AFFILIATE_SCREENSHOTS+"/removed-ugreen-"+(lang.slice(1)||"en")+"-"+width+".png"});
  }
  await page.close();
  console.log("Retired affiliate guide rendered:",lang||"en",width+"px width");
 }

 // Test real rendered banners with simulated eligible/ineligible country codes.
 // All non-local network traffic is blocked; no ad impressions or clicks are generated.
 const routes=[
   ["/guides/headshots-cvs-and-showreels.html","wondershare","GB"],
   ["/share-your-news/","pressrelease","GB"],
   ["/guides/self-tape-editing-and-compression.html","corel","US"],
   ["/guides/self-tape-editing-and-compression.html","filmora","GB"],
   ["/casting-opportunities/","corel","US"]
 ];
 const langs=["","/de","/fr","/es","/it","/ja","/ko","/uk","/zh-cn"];
 const frames=[];
 async function reviewMarket(lang,route,id,country,width,eligible,screenshot=true,gpc=false){
   const page=await browser.newPage({viewport:{width,height:844},deviceScaleFactor:1,isMobile:width===390,hasTouch:width===390});
   let lookups=0;
   try{
     if(gpc)await page.addInitScript(()=>Object.defineProperty(navigator,"globalPrivacyControl",{value:true}));
     await page.route("**/*",r=>{
       const u=r.request().url();
       if(u.startsWith(base+"/"))return r.continue();
       if(u==="https://actinguk-analytics.actinguk.workers.dev/cdn-cgi/trace"){
         lookups++;return r.fulfill({status:200,headers:{"access-control-allow-origin":"*","content-type":"text/plain"},body:"loc="+country+"\n"});
       }
       return r.abort();
     });
     await page.goto(base+lang+route,{waitUntil:"domcontentloaded"});
     const reject=page.getByText("Continue without accepting",{exact:true});
     if(await reject.count()&&await reject.isVisible())await reject.click();
     const block=page.locator('[data-cj-market-banner="'+id+'"]');
     assert.equal(await block.count(),1,lang+route);
     if(!eligible){
       await page.waitForTimeout(400);
       assert.equal(await block.isVisible(),false,lang+route+country);
       assert.equal(await block.locator("a[href]").count(),0);
       assert.equal(lookups,gpc?0:1);
       if(id==="wondershare")assert.ok(await page.locator('main a[href$="/headshots/"]').count()>=1,lang+route+" independent headshot link retained");
       return;
     }
     await block.waitFor({state:"visible",timeout:7000});
     const link=block.locator("a.affiliate-banner-link"),img=link.locator("img");
     await block.evaluate(e=>e.scrollIntoView({block:"center",behavior:"instant"}));
     await page.waitForFunction(()=>{const i=document.querySelector("[data-cj-market-banner]:not([hidden]) img");return i?.complete&&i.naturalWidth>0;},{},{timeout:7000});
     await img.evaluate(e=>e.decode());
     assert.equal(await link.getAttribute("data-affiliate"),id);
     assert.equal(await link.getAttribute("data-market"),country);
     assert.match(await link.getAttribute("rel"),/\bsponsored\b/);
     assert.equal(lookups,1);
     assert.equal(await block.locator(".cj-context,.cj-disclosure,p").count(),0,lang+route+" no publisher-authored copy");
     assert.equal((await block.innerText()).trim(),"",lang+route+" creative only");
     assert.ok(await img.evaluate(e=>e.complete&&e.naturalWidth>0&&e.naturalHeight>0));
     const a=await link.boundingBox(),b=await block.boundingBox();
     assert.ok(a&&b&&a.x>=0&&a.x+a.width<=width+1);
     if(id==="filmora"){
       assert.ok(a.width<=601&&a.width>0);
       assert.ok(Math.abs(a.width/a.height-600/448)<.015);
     }
     if(id==="wondershare"){
       assert.ok(a.width<=301&&a.width>0);
       assert.ok(Math.abs(a.width/a.height-300/250)<.015);
     }
     const delta=width===390?Math.abs(a.x+a.width/2-b.x-b.width/2):Math.abs(a.x-b.x);
     assert.ok(delta<3,JSON.stringify({lang,route,width,delta,a,b}));
     if(route.includes("/guides/")){
       assert.equal(await page.locator("main a[href]").evaluateAll(as=>as.filter(a=>!a.closest("nav,footer,header")&&!a.hasAttribute("hreflang")&&!a.dataset.affiliate).length),0);
     }
     if(route==="/casting-opportunities/")assert.ok(await page.locator("main a[href]").count()>5);
     if(route==="/share-your-news/")assert.equal(await page.locator("#pitch").count(),1);
     if(process.env.AFFILIATE_SCREENSHOTS&&screenshot){
       const fname=process.env.AFFILIATE_SCREENSHOTS+"/market-"+(lang.slice(1)||"en")+"-"+route.replace(/\//g,"_").replace(/\.html$/,"").replace(/^_|_$/g,"")+"-"+id+"-"+width;
       await block.screenshot({path:fname+".png"});
       await page.screenshot({path:fname+"-context.png"});
     }
     console.log("Country-eligible rendered banner OK:",lang||"en",route,width,country);
   }finally{await page.close();}
 }
 const tasks=[];
 for(const lang of langs)for(const [route,id,country] of routes){
   if(lang&&route==="/share-your-news/")continue;
   for(const width of [390,1280])tasks.push(()=>reviewMarket(lang,route,id,country,width,true));
 }
 for(const [route,id] of routes){
   tasks.push(()=>reviewMarket("",route,id,"AU",390,false,false));
   tasks.push(()=>reviewMarket("",route,id,"DE",1280,false,false));
 }
 tasks.push(()=>reviewMarket("","/share-your-news/","pressrelease","GB",390,false,false,true));
 for(const lang of langs)for(const width of [390,1280])tasks.push(()=>reviewMarket(lang,"/guides/headshots-cvs-and-showreels.html","wondershare","US",width,false,false));
 tasks.push(()=>reviewMarket("","/guides/headshots-cvs-and-showreels.html","wondershare","GB",390,false,false,true));
 for(let i=0;i<tasks.length;i+=3)await Promise.all(tasks.slice(i,i+3).map(f=>f()));
} finally {await browser.close();}


