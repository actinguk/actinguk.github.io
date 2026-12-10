import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import { route } from './original-layout.mjs';
const base=process.env.SITE_BASE || 'http://127.0.0.1:8787';
const browser=await chromium.launch(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{});
const locales=['de','fr','es','ko','zh-cn','ja','it'];
try {
  for(const width of [390,1440]) {
    const page=await browser.newPage({viewport:{width,height:900}});
    const errors=[];
    page.on('pageerror', error=>errors.push(error.message));
    page.on('response', response=>{ if(response.url().startsWith(base)&&!response.ok()&&response.status()!==304) errors.push(response.url()+' '+response.status()); });
    const start=await page.goto(base+'/de'+route,{waitUntil:'networkidle'});
    assert.equal(start.status(),200);
    for(const locale of locales) {
      await page.locator('[data-language-picker] a[href="/'+locale+route+'"]').click();
      await page.waitForURL(base+'/'+locale+route);
      await page.waitForLoadState('networkidle');
      assert.equal(await page.locator('html').getAttribute('lang'),locale==='zh-cn'?'zh-CN':locale);
      assert.equal(await page.locator('h1').count(),1);
      assert.equal(await page.locator('.calendar-brief').count(),2);
      assert.equal(await page.locator('.calendar-brief-section').count(),6);
      assert.equal(await page.locator('meta[name="robots"]').getAttribute('content'),'noindex,nofollow');
      assert.equal(await page.locator('audio, script[src], link[rel=canonical]').count(),0);
      assert.equal(await page.locator('[data-language-picker] [aria-current]').count(),1);
      assert.equal(await page.locator('[data-language-picker] [lang=en-GB]').getAttribute('href'),'https://actinguk.com'+route);
      for(const url of ['https://www.shortfilms.org.uk/industry','https://www.whatsonstage.com/news/hosts-announced-for-27th-annual-whatsonstage-awards_1736332/']) assert.equal(await page.locator('main a[href="'+url+'"]').count(),1);
      await page.locator('figure').scrollIntoViewIfNeeded();
      await page.waitForFunction(()=>document.querySelector('figure img').naturalWidth>0);
      assert.equal(await page.evaluate(()=>document.styleSheets.length),3);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow: '+locale+' '+width);
      console.log(width+'px '+locale+': 2 complete events, switching, image, official links and no overflow');
    }
    assert.deepEqual(errors,[]);
    await page.close();
  }
} finally { await browser.close(); }
