import {chromium} from "playwright";
import assert from "node:assert/strict";
const base=process.env.SITE_BASE;if(!base)throw Error("Set SITE_BASE");
const browser=await chromium.launch({headless:true});
try{
 for(const lang of ["","/de","/fr","/es","/it","/ja","/ko","/uk","/zh-cn"]){
  const page=await browser.newPage({viewport:{width:390,height:844}});
  await page.route("**/*",r=>r.request().url().startsWith(base+"/")?r.continue():r.abort());
  await page.goto(base+lang+"/guides/protect-your-online-identity-as-an-actor.html",{waitUntil:"domcontentloaded"});
  const link=page.locator(".content p a.affiliate-inline-link");
  assert.equal(await link.count(),1);assert.ok(await link.isVisible());
  assert.equal(await link.innerText(),"NordPass*");
  const rect=await link.boundingBox();
  assert.ok(rect&&rect.height<=70&&rect.x>=0&&rect.x+rect.width<=391,JSON.stringify({lang,rect}));
  assert.equal(await page.locator(".affiliate-card,.affiliate-end-link,[data-jalbum-picker]").count(),0);
  assert.ok(await page.locator(".affiliate-disclosure").isVisible());
  assert.equal(await link.evaluate(e=>getComputedStyle(e).textDecorationLine),"underline");
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+3));
  await page.goto(base+lang+"/guides/headshots-cvs-and-showreels.html",{waitUntil:"domcontentloaded"});
  assert.equal(await page.locator('[data-jalbum-picker],[data-affiliate="jalbum"]').count(),0);
  await page.close();
  console.log("Mobile editorial affiliate review OK:",lang||"en",Math.round(rect.height)+"px");
 }
} finally {await browser.close();}
