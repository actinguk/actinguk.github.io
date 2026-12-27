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
  const link=page.locator(".content a.affiliate-banner-link");
  assert.equal(await page.locator(".content p a").count(),0,lang);
  assert.equal(await page.locator("main a[href]").evaluateAll(as=>as.filter(a=>!a.closest("nav")).length),1,lang);
  assert.equal(await link.count(),1);assert.ok(await link.isVisible());
  const img=link.locator("img");
  await link.evaluate(e=>e.scrollIntoView({block:"center",inline:"nearest",behavior:"instant"}));
  await img.evaluate(e=>e.decode());
  const rect=await link.boundingBox();
  assert.ok(rect&&rect.width>=280&&rect.width<=601&&rect.x>=0&&rect.x+rect.width<=width+1&&Math.abs(rect.height/rect.width-628/1200)<0.015,JSON.stringify({lang,rect}));
  assert.ok(await img.evaluate(e=>e.complete&&e.naturalWidth===1200&&e.naturalHeight===628&&e.alt.trim().length>10));
  assert.equal(await page.locator(".affiliate-card,.affiliate-end-link,[data-jalbum-picker]").count(),0);
  assert.ok(await page.locator(".affiliate-disclosure").isVisible());
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+3));
  if(process.env.AFFILIATE_SCREENSHOTS){
    const name=process.env.AFFILIATE_SCREENSHOTS+"/"+(lang.slice(1)||"en")+"-"+width;
    await page.evaluate(()=>window.scrollTo({top:0,behavior:"instant"}));
    await page.screenshot({path:name+"-header.png"});
    await link.evaluate(e=>e.scrollIntoView({block:"center",inline:"nearest",behavior:"instant"}));
    await page.waitForFunction(()=>{const a=document.querySelector(".affiliate-banner-link");const r=a.getBoundingClientRect();return r.top>120&&r.bottom<innerHeight-30;});
    await page.screenshot({path:name+".png"});
    await link.locator("..").screenshot({path:name+"-paragraph.png"});
  }
  await page.goto(base+lang+"/guides/headshots-cvs-and-showreels.html",{waitUntil:"domcontentloaded"});
  assert.equal(await page.locator('[data-jalbum-picker],[data-affiliate="jalbum"]').count(),0);
  await page.close();
  console.log("Mobile editorial affiliate review OK:",lang||"en",width+"px width, "+Math.round(rect.height)+"px banner");
 }
} finally {await browser.close();}
