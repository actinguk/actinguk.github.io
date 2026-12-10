import { chromium } from 'playwright';
import assert from 'node:assert/strict';
const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
try {
 const context=await browser.newContext({viewport:{width:1280,height:900}});
 const urls=[];
 await context.addInitScript(()=>Object.defineProperty(navigator,'webdriver',{get:()=>false}));
 await context.route('https://www.kirill.co.uk/**',r=>r.fulfill({status:200,body:'Test target only'}));
 await context.route('https://actinguk-analytics.actinguk.workers.dev/collect',async route=>{
   const q=route.request(),event=JSON.parse(q.postData());
   // The actual tested Worker expressly short-circuits paths under /statistics/.
   // Never send the original event to the live database.
   const req=await route.fetch({postData:JSON.stringify({...event,type:'pageview',path:'/statistics/transport-check',detail:''}),timeout:8000});
   urls.push({type:event.type,origin:(await q.allHeaders()).origin,status:req.status()});
   await route.fulfill({response:req});
 });
 const page=await context.newPage();
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const r=await page.goto('https://actinguk.com/journal/acting-headshots-london.html',{waitUntil:'domcontentloaded',timeout:25000});
 assert.equal(r.status(),200);
 await page.locator('.portfolio-grid a').first().click();
 for(let i=0;i<120&&!urls.some(x=>x.type==='headshot_gallery_click');i++)await new Promise(r=>setTimeout(r,100));
 console.log(JSON.stringify({tested:urls,errors}));
 for(const type of ['pageview','headshot_guide_view','headshot_gallery_view','headshot_gallery_click','headshot_click']){
   assert.ok(urls.some(x=>x.type===type&&x.origin==='https://actinguk.com'&&x.status===204),type+' not delivered');
 }
}finally{await browser.close();}
