import assert from 'node:assert/strict';
import {chromium} from 'playwright';
const base=process.env.SITE_BASE || 'http://127.0.0.1:8765';
const browser=await chromium.launch({headless:true});
try {
 const pages=['/regional-casting/','/regional-casting/scotland/','/regional-casting/scotland/glasgow/','/ja/regional-casting/scotland/glasgow/','/uk/regional-casting/scotland/aberdeen/','/casting-opportunities/'];
 for(const width of [1440,390]){
  const page=await browser.newPage({viewport:{width,height:900}});
  for(const path of pages){
   const response=await page.goto(base+path,{waitUntil:'domcontentloaded'});
   assert.equal(response.status(),200,path);
   assert.equal(await page.locator('main h1').count(),1,path);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),path+' horizontal overflow');
   if(path.includes('/regional-casting/')){
    assert.equal(await page.locator('link[rel=alternate][hreflang]').count(),10,path);
    assert.equal(await page.locator('.language-chip a').count(),9,path);
    assert.ok(await page.locator('main a[target=_blank]').count()>=2,path);
    const cards=await page.locator('article.tile[data-opportunity-id] h3 a').evaluateAll(links=>links.map(a=>({href:a.href,target:a.target,rel:a.rel})));
    assert.ok(cards.every(a=>a.href.startsWith('https://')&&a.target==='_blank'&&a.rel.includes('noopener')),path+' direct external job links');
    if(path==='/regional-casting/scotland/glasgow/') {
     const link=page.locator('article[data-opportunity-id="scottish-opera-production-technician"] h3 a');
     if(await link.count()) assert.equal(await link.getAttribute('href'),'https://www.scottishopera.org.uk/vacancies/production-technician/');
    }
   } else {
    assert.equal(await page.locator('main a[href="/regional-casting/"]').count(),1,path);
    assert.equal(await page.locator('button[data-job-filter=closing48]').count(),1,path);
   }
  }
  await page.close();
 }
 console.log('Regional desktop and mobile checks passed');
} finally {await browser.close();}
