import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const src=process.cwd();
const base='https://actinguk.com';
const guide='/journal/acting-headshots-london.html';
const html=fs.readFileSync(src+guide);
const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
try{
 for(const viewport of [{width:390,height:844},{width:1440,height:900}]){
   const context=await browser.newContext({viewport});
   const events=[];
   // All requests fulfilled locally or rejected. The live database never receives this test traffic.
   await context.route('**/*',async route=>{
     const req=route.request(),u=new URL(req.url());
     if(u.origin==='https://actinguk-analytics.actinguk.workers.dev'&&u.pathname==='/collect'){
       events.push(JSON.parse(req.postData())); return route.fulfill({status:204});
     }
     if(u.origin===base){
       if(u.pathname===guide)return route.fulfill({status:200,contentType:'text/html',body:html});
       if(u.pathname.startsWith('/assets/')&&/^[a-zA-Z0-9./_-]+$/.test(u.pathname)&&fs.existsSync(src+u.pathname)&&fs.statSync(src+u.pathname).isFile()) return route.fulfill({path:src+u.pathname});
     }
     if(req.resourceType()==='image')return route.fulfill({status:200,contentType:'image/svg+xml',body:'<svg xmlns="http://www.w3.org/2000/svg" width="500" height="600"><rect width="500" height="600" fill="#ccc"/></svg>'});
     return route.abort();
   });
   await context.addInitScript(()=>Object.defineProperty(navigator,'webdriver',{get:()=>false}));
   const page=await context.newPage();
   page.on('popup',p=>p.close().catch(()=>{}));
   await page.goto(base+guide);
   const until=async (kind,n=1)=>{for(let i=0;i<60;i++){if(events.filter(x=>x.type===kind).length>=n)return; await new Promise(r=>setTimeout(r,25));}throw Error('Missing '+kind+' '+JSON.stringify(events));};
   await until('headshot_guide_view');
   const photos=page.locator('.portfolio-grid a');
   assert.equal(await photos.count(),2);
   await photos.first().locator('img').scrollIntoViewIfNeeded();
   await until('headshot_gallery_view');
   await page.locator('h1').scrollIntoViewIfNeeded(); await photos.last().locator('img').scrollIntoViewIfNeeded();
   await photos.first().click(); await until('headshot_gallery_click'); await photos.last().click();
   await page.locator('[data-headshot-link="prices"]').click(); await until('headshot_price_click');
   await page.locator('[data-headshot-link="portfolio"]').click(); await until('headshot_portfolio_click');
   assert.equal(events.filter(x=>x.type==='headshot_gallery_view').length,1);
   assert.equal(events.filter(x=>x.type==='headshot_gallery_click').length,1);
   assert.equal(events.filter(x=>x.type==='headshot_price_click').length,1);
   assert.equal(events.filter(x=>x.type==='headshot_portfolio_click').length,1);
   console.log(viewport.width+'px: gallery sighting and separate clicks, no duplicates; zero production writes.');
   await context.close();
 }
}finally{await browser.close();}
