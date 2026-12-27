import {chromium} from "playwright";
import assert from "node:assert/strict";
const base=process.env.SITE_BASE;if(!base)throw Error("Set SITE_BASE");
const browser=await chromium.launch({headless:true});
try{
 for(const lang of ["","/de","/fr","/es","/it","/ja","/ko","/uk","/zh-cn"]){
  const page=await browser.newPage({viewport:{width:390,height:844}});
  await page.route("**/*",r=>r.request().url().startsWith(base+"/")?r.continue():r.abort());
  await page.goto(base+lang+"/guides/protect-your-online-identity-as-an-actor.html",{waitUntil:"domcontentloaded"});
  const card=page.locator(".affiliate-card.affiliate-compact");
  assert.equal(await card.count(),1);
  const rect=await card.boundingBox();
  assert.ok(rect&&rect.height<=290&&rect.x>=0&&rect.x+rect.width<=391,JSON.stringify({lang,rect}));
  assert.equal(await card.locator("a").count(),1);
  assert.equal(await card.locator("select,input,form").count(),0);
  assert.ok(await card.locator(".affiliate-label").isVisible());
  assert.ok(await card.locator("a").isVisible());
  assert.ok((await card.innerText()).length<=190);
  await page.goto(base+lang+"/guides/headshots-cvs-and-showreels.html",{waitUntil:"domcontentloaded"});
  assert.equal(await page.locator('[data-jalbum-picker],[data-affiliate="jalbum"]').count(),0);
  await page.close();
  console.log("Mobile affiliate review OK:",lang||"en",Math.round(rect.height)+"px");
 }
} finally {await browser.close();}
