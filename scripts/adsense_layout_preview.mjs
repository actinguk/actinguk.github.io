import fs from 'node:fs';
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const site=process.env.SITE_BASE, out=process.env.PREVIEW_OUT, manifest=JSON.parse(fs.readFileSync(process.env.PREVIEW_JSON,'utf8'));
assert.equal(manifest.length,10);
const browser=await chromium.launch({headless:true});
try{
 for (const [i,item] of manifest.entries()) for(const width of [390,1280]){
  const page=await browser.newPage({viewport:{width,height:844},deviceScaleFactor:1,isMobile:width===390,hasTouch:width===390});
  // Only the local exported website may load, and no advertising URLs may be requested.
  let forbidden=[];await page.route('**/*',route=>{const u=route.request().url();if(/googlesyndication|doubleclick|googleadservices|adsbygoogle/.test(u)){forbidden.push(u);return route.abort();}return u.startsWith(site+'/')?route.continue():route.abort();});
  await page.goto(site+item.path,{waitUntil:'domcontentloaded'});
  const reject=page.getByText('Continue without accepting',{exact:true});await reject.waitFor({state:'visible',timeout:6000}).catch(()=>{});if(await reject.isVisible().catch(()=>false))await reject.click();
  await page.evaluate(()=>document.fonts.ready);
  const slot=page.locator('.adsense-layout-preview');assert.equal(await slot.count(),1);assert.equal(await slot.locator('a,button,iframe,script').count(),0);assert.equal(await slot.locator('.preview-ad-badge').innerText(),'Ad');assert.doesNotMatch(await slot.innerText(),/AdSense|advertisement|layout preview|no advertising requests/i);
  await slot.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}));
  await page.waitForFunction(()=>{const r=document.querySelector('.adsense-layout-preview').getBoundingClientRect();return r.y>100&&r.bottom<innerHeight-10;});
  const rect=await slot.boundingBox();assert.ok(rect.x>=0&&rect.width>=280&&rect.x+rect.width<=width+1&&rect.height<420);
  const alignment=await slot.evaluate(e=>{const r=e.getBoundingClientRect(),text=e.previousElementSibling.getBoundingClientRect();return {adLeft:r.left,textLeft:text.left,adCenter:(r.left+r.right)/2,textCenter:(text.left+text.right)/2};});
  if(width===1280) assert.ok(Math.abs(alignment.adLeft-alignment.textLeft)<=2,JSON.stringify(alignment));
  else assert.ok(Math.abs(alignment.adCenter-alignment.textCenter)<=2,JSON.stringify(alignment));
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+3));
  assert.equal(forbidden.length,0);
  await page.screenshot({path:out+'/'+String(i+1).padStart(2,'0')+'-'+width+'.png'});
  console.log(i+1,item.path,width,Math.round(rect.width),Math.round(rect.height));
  await page.close();
 }
}finally{await browser.close();}
