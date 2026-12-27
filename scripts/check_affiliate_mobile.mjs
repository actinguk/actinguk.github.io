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
  const link=page.locator(".content p a.affiliate-inline-link");
  // Check the actual rendered paragraph and all prose links, not just the paid link.
  const anchors=await page.locator(".content p a").evaluateAll(as=>as.map(a=>{
    const range=document.createRange();range.selectNodeContents(a);
    const rects=[...range.getClientRects()].filter(r=>r.width>0&&r.height>0);
    return {text:a.textContent,lines:rects.length,ratio:a.textContent.length/a.closest("p").textContent.length};
  }));
  assert.equal(anchors.length,1,JSON.stringify({lang,anchors}));
  assert.ok(anchors.every(a=>a.text.length<=34&&a.lines<=2&&a.ratio<=0.5),JSON.stringify({lang,anchors}));
  assert.equal(await page.locator("main a[href]").evaluateAll(as=>as.filter(a=>!a.closest("nav")).length),1,lang);
  assert.equal(await link.count(),1);assert.ok(await link.isVisible());
  assert.equal(await link.innerText(),"NordPass*");
  const rect=await link.boundingBox();
  assert.ok(rect&&rect.height<=70&&rect.x>=0&&rect.x+rect.width<=width+1,JSON.stringify({lang,rect}));
  assert.equal(await page.locator(".affiliate-card,.affiliate-end-link,[data-jalbum-picker]").count(),0);
  assert.ok(await page.locator(".affiliate-disclosure").isVisible());
  assert.equal(await link.evaluate(e=>getComputedStyle(e).textDecorationLine),"underline");
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+3));
  if(process.env.AFFILIATE_SCREENSHOTS){
    const name=process.env.AFFILIATE_SCREENSHOTS+"/"+(lang.slice(1)||"en")+"-"+width;
    await page.screenshot({path:name+"-header.png"});
    await link.evaluate(e=>e.scrollIntoView({block:"center",inline:"nearest",behavior:"instant"}));
    await page.waitForFunction(()=>{const a=document.querySelector(".affiliate-inline-link");const r=a.getBoundingClientRect();return r.top>120&&r.bottom<innerHeight-30;});
    await page.screenshot({path:name+".png"});
    await link.locator("..").screenshot({path:name+"-paragraph.png"});
  }
  await page.goto(base+lang+"/guides/headshots-cvs-and-showreels.html",{waitUntil:"domcontentloaded"});
  assert.equal(await page.locator('[data-jalbum-picker],[data-affiliate="jalbum"]').count(),0);
  await page.close();
  console.log("Mobile editorial affiliate review OK:",lang||"en",width+"px width, "+Math.round(rect.height)+"px link");
 }
} finally {await browser.close();}
