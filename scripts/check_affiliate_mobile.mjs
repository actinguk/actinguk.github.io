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
  await page.close();
  console.log("Retired affiliate guide rendered:",lang||"en",width+"px width");
 }
} finally {await browser.close();}
