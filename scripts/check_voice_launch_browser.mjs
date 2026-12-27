/* Independent mobile/desktop launch regression checks against the local export. */
import { chromium } from 'playwright';
import assert from 'node:assert/strict';
const base=process.env.SITE_BASE || 'http://127.0.0.1:8765';
const origin=new URL(base).origin;
const langs={'':'en-GB','de':'de','fr':'fr','es':'es','it':'it','uk':'uk','ja':'ja','ko':'ko','zh-cn':'zh-CN'};
const slugs=['voice-acting-pay-uk','video-game-voice-acting','ai-voice-cloning-performer-rights-uk','hitchcock-blackmail-1929-history-of-voice-acting'];
const browser=await chromium.launch({headless:true});
let checks=0;
try {
 const tasks=Object.entries(langs).flatMap(([locale,lang])=>[320,390,1440].map(width=>({locale,lang,width})));
 async function test({locale,lang,width}) {
  const prefix=locale?'/'+locale:'', hub=prefix+'/voice-acting-jobs/';
  const ctx=await browser.newContext({viewport:{width,height:900}});
  // Audit only the local export; never emit visits to the real analytics service.
  await ctx.route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.abort());
  const page=await ctx.newPage();
  const noOverflow=async()=>assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+3),page.url()+' overflows at '+width);
  try {
   assert.equal((await page.goto(base+hub,{waitUntil:'domcontentloaded'})).status(),200);
   assert.equal(await page.locator('html').getAttribute('lang'),lang);
   await noOverflow();
   assert.equal(await page.locator('.voice-editorial-card a').count(),4);
   assert.equal(await page.locator('.voice-jobs-sources').count(),0);
   const images=page.locator('.voice-editorial-thumb');assert.equal(await images.count(),4);
   for(const im of await images.all()) {
    assert.match(await im.getAttribute('src'),/-thumb\.webp$/);
    await im.scrollIntoViewIfNeeded();
    const element=await im.elementHandle();
    await page.waitForFunction(e=>e.complete&&e.naturalWidth>0,element,{timeout:10000});
    await im.evaluate(e=>e.decode());
    assert.ok(await im.evaluate(e=>e.naturalWidth>0));
   }
   const interfaceData=await page.evaluate(()=>{
    const names=[...document.querySelectorAll('.voice-job-apply,.voice-agency-links a')].map(e=>e.getAttribute('aria-label'));
    return [names.every(x=>x&&x.includes(' — ')),new Set(names).size===names.length,
      [...document.querySelectorAll('[data-voice-filter],[data-agency-filter]')].every(e=>e.getAttribute('aria-labelledby')&&document.getElementById(e.getAttribute('aria-labelledby'))&&document.getElementById(e.getAttribute('aria-controls'))),
      [...document.querySelectorAll('#voice-job-count,#voice-agency-count')].every(e=>e.getAttribute('aria-live')==='polite'&&e.getAttribute('aria-atomic')==='true')];
   });
   assert.deepEqual(interfaceData,[true,true,true,true]);
   const region=page.locator('[data-agency-filter="region"]');await region.waitFor({state:'visible'});
   await region.selectOption('uk');assert.equal(await page.locator('.voice-agency-card:not([hidden]):not([data-agency-region="uk"])').count(),0);
   await region.selectOption('all');
   if(width!==320) for(const slug of slugs) {
    const path=hub+slug+'.html';assert.equal((await page.goto(base+path,{waitUntil:'domcontentloaded'})).status(),200);
    assert.equal(await page.locator('html').getAttribute('lang'),lang);await noOverflow();
    assert.equal(await page.locator('[data-voice-related] a').count(),3);
    assert.ok(await page.locator('[data-voice-related] a').evaluateAll((els,p)=>els.every(a=>a.getAttribute('href').startsWith(p)),hub));
    const im=page.locator('.voice-story-image img');await im.scrollIntoViewIfNeeded();
    const element=await im.elementHandle();
    await page.waitForFunction(e=>e.complete&&e.naturalWidth>0,element,{timeout:10000});
    await im.evaluate(e=>e.decode());
    assert.ok(await im.evaluate(e=>e.naturalWidth>0));
    checks++;
   }
   checks++;console.log('Voice audit browser',locale||'en',width,'PASS');
  } finally {await ctx.close();}
 }
 // Bound concurrency: a complete 99-page audit without overloading CI memory.
 for(let i=0;i<tasks.length;i+=3) await Promise.all(tasks.slice(i,i+3).map(test));
 console.log('Voice launch browser checks:',checks);
} finally {await browser.close();}
