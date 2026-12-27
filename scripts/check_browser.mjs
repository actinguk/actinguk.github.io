import { chromium } from 'playwright';
const base=process.env.SITE_BASE || 'https://actinguk.com';
const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{})});
const errors=[];
for(const width of [1440,390]){
 const page=await browser.newPage({viewport:{width,height:900}});
 // The UI test must neither change production consent nor record synthetic traffic.
 await page.route('https://actinguk-analytics.actinguk.workers.dev/**',route=>route.abort());
 await page.addInitScript(()=>{Object.defineProperty(navigator,'globalPrivacyControl',{value:true,configurable:true});window.__seoPerf={lcp:0,cls:0};try{new PerformanceObserver(list=>{for(const e of list.getEntries())window.__seoPerf.lcp=e.startTime}).observe({type:'largest-contentful-paint',buffered:true});new PerformanceObserver(list=>{for(const e of list.getEntries())if(!e.hadRecentInput)window.__seoPerf.cls+=e.value}).observe({type:'layout-shift',buffered:true});}catch(e){}});
 page.on('pageerror',e=>errors.push('JS '+e.message));
 for(const path of ['/','/resources/training/rada.html','/resources/training/lamda.html','/training/','/agents/','/casting/','/casting-opportunities/','/voice-acting-jobs/','/guides/','/headshots/','/guides/actor-calendar/','/journal/acting-headshots-london.html','/coaches.html','/journal.html','/news/','/london-fringe-theatre/','/london-fringe-theatre/calendar/','/news/national-theatre-nationwide-funding.html','/london-fringe-theatre/cranford-orange-tree.html']){
  const response=await page.goto(base+path,{waitUntil:'domcontentloaded',timeout:30000});
  if(!response?.ok())errors.push('HTTP '+response?.status()+' '+path+' '+width);
  await page.waitForSelector('h1');
  if(path==='/'||path.includes('/rada.html')){await page.waitForLoadState('load');await page.waitForTimeout(300);const perf=await page.evaluate(()=>({lcp:Math.round(window.__seoPerf?.lcp||0),cls:window.__seoPerf?.cls||0,domReady:Math.round(performance.getEntriesByType('navigation')[0]?.domContentLoadedEventEnd||0)}));console.log('LAB',width,path,JSON.stringify(perf));}
  const info=await page.evaluate(()=>({title:document.title,h1:document.querySelector('h1')?.textContent.trim(),bg:getComputedStyle(document.body).backgroundColor,layout:document.querySelector('.layout')?getComputedStyle(document.querySelector('.layout')).display:null,width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,css:[...document.styleSheets].map(x=>x.href).filter(Boolean)}));
  console.log(width,path,JSON.stringify(info));
  if(!info.h1||!info.css.length||info.bg==='rgba(0, 0, 0, 0)'||(path.includes('/resources/')&&info.layout!=='grid'))errors.push('Unstyled page '+path+' '+width);
  if(info.scroll>info.width+5)errors.push('Horizontal overflow '+path+' '+width);
  if(path==='/'){
   const languagePicker=page.locator('#acting-uk-header .language-chip > summary');
   if(!(await languagePicker.isVisible())) errors.push('Live language picker missing from the shared masthead at '+width+'px');
   else {
    const underline=await languagePicker.locator('.language-chip-label').evaluate(el=>{const style=getComputedStyle(el,'::after');return {height:style.height,display:style.display,color:style.backgroundColor}});
    if(underline.height!=='3px'||underline.display==='none'||underline.color==='rgba(0, 0, 0, 0)') errors.push('Language underline missing at '+width+'px');
    await languagePicker.click();
    const french=page.locator('#acting-uk-header .language-chip a[lang="fr"]');
    if(!(await french.isVisible())) errors.push('Language menu did not open at '+width+'px');
    else if(!/^\/fr\//.test(await french.getAttribute('href')||'')) errors.push('Missing published French destination');
    await languagePicker.press('Escape');
   }

   const cover=page.locator('.call-sheet');
   const edition=cover.locator('.call-sheet-edition time');
   const leadAccent=await cover.locator('.call-sheet-lead').evaluate(el=>({color:getComputedStyle(el).borderLeftColor,width:getComputedStyle(el).borderLeftWidth,dot:getComputedStyle(document.querySelector('.call-sheet-intro h1 span')).color}));
   if(leadAccent.color!==leadAccent.dot||leadAccent.color!=='rgb(151, 96, 44)'||leadAccent.width!=='3px')errors.push('Lead story accent mismatch '+width+' '+JSON.stringify(leadAccent));
   const hero=cover.locator('.call-sheet-lead h2 a');
   const links=cover.getByRole('navigation',{name:'Acting UK quick links'});
   if(!/^\d{4}-\d{2}-\d{2}$/.test(await edition.getAttribute('datetime')||''))errors.push('Missing dated Call Sheet edition');
   if(!/^\/(news|london-fringe-theatre)\/.+\.html$/.test(await hero.getAttribute('href')||''))errors.push('Missing current lead story');
   for(const route of ['/casting-opportunities/','/london-fringe-theatre/calendar/','#start']){
    const link=links.locator('a[href="'+route+'"]');
    const box=await link.boundingBox();
    if(!box||box.y+box.height>900)errors.push('Call Sheet quick link not visible in first screen '+route+' '+width);
   }
  }
  if(path==='/journal/acting-headshots-london.html'){
   const photos=await page.locator('main img').evaluateAll(images=>images.map(img=>{
    const link=img.closest('a');
    return {href:link?.href,target:link?.target,rel:link?.rel,visible:img.getBoundingClientRect().width>0};
   }));
   if(!photos.length||photos.some(photo=>photo.href!=='https://www.kirill.co.uk/'||photo.target!=='_blank'||!photo.rel?.includes('noopener')||!photo.visible))errors.push('Headshot portfolio image link missing or incorrect '+width+' '+JSON.stringify(photos));
  }
  if(path==='/news/'||path==='/london-fringe-theatre/'){
   const card=page.locator('main .tile').first();
   const headline=await card.locator('strong').boundingBox(), photo=await card.locator('img').boundingBox();
   if(!headline||!photo||headline.y>=photo.y)errors.push('Archive image comes before the headline '+path+' '+width);
  }
  if(path==='/london-fringe-theatre/'&&!await page.locator('main a[href="/london-fringe-theatre/calendar/"]').first().isVisible())errors.push('Missing fringe calendar entry point');
  if(path==='/london-fringe-theatre/calendar/'){
   const views=page.getByRole('navigation',{name:'Fringe calendar quick views'});
   for(const id of ['opening-soon','last-chance','this-week']){
    const link=views.locator('a[href="#'+id+'"]');
    if(!await link.isVisible()){errors.push('Missing calendar quick link '+id);continue;}
    await link.click();
    if(!await page.locator('#'+id).isVisible())errors.push('Calendar quick view did not open '+id);
   }
  }
  await page.waitForSelector('#acting-uk-header');
  await page.waitForSelector('#acting-uk-header');
  const masthead=await page.evaluate(()=>{
    const header=document.querySelector('#acting-uk-header'), style=getComputedStyle(header);
    const logo=header.querySelector('.auk-logo'),nav=header.querySelector('.auk-links');
    const active=[...nav.querySelectorAll('a[aria-current]')],current=active[0];
    const lb=logo.getBoundingClientRect(),hb=header.getBoundingClientRect(),nb=nav.getBoundingClientRect();
    return {gradient:style.backgroundImage,headerColor:style.backgroundColor,body:getComputedStyle(document.body).backgroundColor,
      height:hb.height,logoTop:lb.top-hb.top,logoWidth:lb.width,logoImage:getComputedStyle(logo).backgroundImage,
      alignment:Math.abs((nb.top+nb.bottom-lb.top-lb.bottom)/2),
      current:active.map(a=>a.textContent),color:current?getComputedStyle(current).color:null,
      underline:current?getComputedStyle(current).textDecorationLine:null,underlineColor:current?getComputedStyle(current).textDecorationColor:null,allNavy:[...nav.querySelectorAll('a')].every(a=>getComputedStyle(a).color==='rgb(25, 53, 72)')};
  });
  const expectedSection=path.startsWith('/resources/training/')||path==='/training/'?'Training':
    path.startsWith('/agents/')?'Agents':path.startsWith('/casting-opportunities')?'Jobs':path.startsWith('/voice-acting-jobs')?'Voice acting':path.startsWith('/casting')?'Casting':
    path.startsWith('/coaches')?'Coaches':path.startsWith('/guides/actor-calendar/')?'Calendar':path.startsWith('/guides/')||path.startsWith('/headshots/')?'Guides':
    path.startsWith('/journal')?'Journal':path.startsWith('/news/')?'News':
    path.startsWith('/london-fringe-theatre/')?'London Fringe':null;
  if(masthead.gradient!=='none'||masthead.headerColor!==masthead.body||masthead.body!=='rgb(230, 239, 240)'||
    (expectedSection ? masthead.current.length!==1||masthead.current[0]!==expectedSection||masthead.color!=='rgb(25, 53, 72)'||
     masthead.underline!=='underline'||masthead.underlineColor!=='rgb(25, 53, 72)' : masthead.current.length!==0)||!masthead.allNavy||!masthead.logoImage.includes('acting-uk-logo-transparent-20261204.webp')||
    (width===1440&&(masthead.height>104||Math.abs(masthead.logoWidth-106.6)>1||masthead.alignment>2||Math.abs(masthead.logoTop-(path==='/'?11.8:14.2))>1))||
    (width===390&&(Math.abs(masthead.logoWidth-91)>1||Math.abs(masthead.logoTop-(path==='/'?12.1:13.6))>1)))errors.push('Compact masthead mismatch '+path+' '+width+' '+JSON.stringify(masthead));
  const spacing=await page.evaluate(()=>{
    const head=document.querySelector('#acting-uk-header .auk-logo, header .logo'),foot=document.querySelector('footer.site-footer .site-footer-logo'),main=document.querySelector('main.wrap, main .wrap'),nav=document.querySelector('#acting-uk-header .auk-masthead, header .wrap.nav');
    if(!head||!main||!nav)return null;
    const bounds=main.getBoundingClientRect(), style=getComputedStyle(main);
    const left=bounds.left+parseFloat(style.paddingLeft),right=bounds.right-parseFloat(style.paddingRight);
    const visible=[...nav.querySelectorAll('a,button')].filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden');
    return {left,right,logo:head.getBoundingClientRect().left,footer:foot?.getBoundingClientRect().left,navLeft:Math.min(...visible.map(e=>e.getBoundingClientRect().left)),navRight:Math.max(...visible.map(e=>e.getBoundingClientRect().right))};
  });
  if(spacing&&(Math.abs(spacing.logo-spacing.left)>2||(spacing.footer!=null&&Math.abs(spacing.footer-spacing.left)>2)||spacing.navLeft<spacing.left-2||spacing.navRight>spacing.right+2))errors.push('Inconsistent header/footer gutters '+path+' '+width+' '+JSON.stringify(spacing));
 }
 await page.goto(base+'/',{waitUntil:'domcontentloaded'});
 await page.waitForSelector('#acting-uk-header');
 await page.keyboard.press('Tab');
 const focus=await page.evaluate(()=>document.activeElement?.className);
 if(!String(focus).includes('skip'))errors.push('Keyboard skip link not first focus');
 const header=page.locator('#acting-uk-header');
 const nav=header.getByRole('navigation',{name:'Main navigation'});
 if(width===390){
  const toggle=header.getByRole('button',{name:/navigation/i});
  await toggle.focus();
  await page.keyboard.press('Enter');
  if(await toggle.getAttribute('aria-expanded')!=='true')errors.push('Mobile keyboard could not open the menu');
  await page.keyboard.press('Tab');
  if(!await nav.locator('a').first().evaluate(link=>link===document.activeElement))errors.push('Tab did not reach the first mobile navigation link');
  await page.keyboard.press('Escape');
  if(await toggle.getAttribute('aria-expanded')!=='false'||!await toggle.evaluate(button=>button===document.activeElement))errors.push('Escape did not close the mobile menu and restore focus');
  await toggle.click();
 }
 await nav.getByRole('link',{name:'Calendar',exact:true}).click();
 await page.waitForURL('**/guides/actor-calendar/');
 await page.waitForFunction(()=>document.querySelector('#acting-uk-header .auk-links a[aria-current]')?.textContent==='Calendar');
 await page.goto(base+'/news/',{waitUntil:'domcontentloaded'});
 const jobsHeader=page.locator('#acting-uk-header');
 if(width===390) await jobsHeader.getByRole('button',{name:/open navigation/i}).click();
 await jobsHeader.getByRole('link',{name:'Jobs',exact:true}).click();
 await page.waitForURL('**/casting-opportunities/');
 await page.waitForFunction(()=>document.querySelector('#acting-uk-header .auk-links a[aria-current="page"]')?.textContent==='Jobs');
 const voiceHeader=page.locator('#acting-uk-header');
 if(width===390) await voiceHeader.getByRole('button',{name:/open navigation/i}).click();
 await voiceHeader.getByRole('link',{name:'Voice acting',exact:true}).click();
 await page.waitForURL('**/voice-acting-jobs/');
 await page.waitForFunction(()=>document.querySelector('#acting-uk-header .auk-links a[aria-current="page"]')?.textContent==='Voice acting');
 for(const id of ['jobs','craft','rights','history','agencies']){
  const link=page.locator('.voice-quick a[href="#'+id+'"]');
  if(!await link.isVisible()||!await page.locator('#'+id).isVisible())errors.push('Voice desk section or jump missing '+width+' '+id);
 }
 if(!(await page.locator('#voice-listings a[href="/casting-opportunities/"]').isVisible()))errors.push('Voice desk jobs link missing '+width);
 if(await page.locator('.voice-jobs-sources').count())errors.push('Removed competitor panel returned '+width);
 await page.waitForFunction(()=>document.querySelector('[data-voice-rendered="true"]')!==null);
 if(await page.locator('[data-voice-rendered="true"]').count()!==1)errors.push('Voice overlay duplicate '+width);
 if(await page.locator('.voice-job-card:not([hidden])').count()!==Number(await page.locator('[data-voice-count]').textContent()))errors.push('Voice count mismatch '+width);
 const mode=page.locator('[data-voice-filter="mode"]');
 if(await mode.isVisible() && await mode.locator('option[value="remote"]').count()){
  await mode.selectOption('remote');
  if(await page.locator('.voice-job-card:not([hidden]):not([data-voice-mode="remote"])').count())errors.push('Voice mode filter mismatch '+width);
  await mode.selectOption('all');
 }
 await page.waitForFunction(()=>document.querySelector('[data-agency-rendered="true"]')!==null);
 if(await page.locator('[data-agency-rendered="true"]').count()!==1)errors.push('Agency overlay duplicate '+width);
 if(await page.locator('.voice-agency-card:not([hidden])').count()!==Number(await page.locator('[data-agency-count]').textContent()))errors.push('Agency count mismatch '+width);
 const agencyRegion=page.locator('[data-agency-filter="region"]');
 const agencySpecialism=page.locator('[data-agency-filter="specialisms"]');
 await agencyRegion.selectOption('uk');
 if(await page.locator('.voice-agency-card:not([hidden]):not([data-agency-region="uk"])').count())errors.push('Agency region filter mismatch '+width);
 await agencyRegion.selectOption('all');
 const agencyOption=await agencySpecialism.locator('option:not([value="all"])').first().getAttribute('value');
 await agencySpecialism.selectOption(agencyOption);
 if(await page.locator('.voice-agency-card:not([hidden])').evaluateAll((cards,option)=>cards.some(c=>!c.dataset.agencySpecialisms.split(/\s+/).includes(option)),agencyOption))errors.push('Agency specialism filter mismatch '+width);
 await agencySpecialism.selectOption('all');
 if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+3))errors.push('Voice agency page overflows '+width);
 const storyLinks=page.locator('.voice-editorial-card>a');
 if(await storyLinks.count()!==4)errors.push('Voice editorial cards missing '+width);
 const storyHrefs=await storyLinks.evaluateAll(links=>links.map(a=>a.getAttribute('href')));
 if(await page.locator('.voice-editorial-card img').count()!==4)errors.push('Voice editorial thumbnails missing '+width);
 for(const href of storyHrefs){
  await page.goto(base+href,{waitUntil:'domcontentloaded'});
  if(await page.locator('link[rel="canonical"]').getAttribute('href')!=='https://actinguk.com'+href)errors.push('Voice article canonical mismatch '+href);
  try {
   await page.locator('.voice-story .content').waitFor({state:'visible',timeout:10000});
   const photo=page.locator('.voice-story-image img');
   await photo.scrollIntoViewIfNeeded({timeout:10000});
   await photo.waitFor({state:'visible',timeout:10000});
   await page.waitForFunction(()=>{const image=document.querySelector('.voice-story-image img');return image && image.complete && image.naturalWidth>0},{},{timeout:10000});
  } catch(e) { errors.push('Voice article body or successfully decoded photo missing '+href+' '+e.message); }
  if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+3))errors.push('Voice editorial page overflows '+href);
 }



 await page.goto(base+'/',{waitUntil:'domcontentloaded'});
 const disclosure=page.locator('#directory-search');
 if(await disclosure.getAttribute('open')!==null)errors.push('Homepage directory expanded by default '+width);
 await disclosure.locator('summary').click();
 if(await disclosure.getAttribute('open')===null)errors.push('Directory disclosure did not open '+width);
 await page.locator('#search').fill('RADA');
 if(!(await page.locator('#entries').innerText()).includes('RADA'))errors.push('Directory search failed');
 const count=await page.locator('#entries .entry').count();
 await page.locator('#search').fill('');
 const initial=await page.locator('#entries .entry').count();
 await page.getByRole('button',{name:'Show more',exact:true}).click();
 if(!(await page.locator('#entries .entry').count()>initial)||count<1)errors.push('Directory pagination failed '+width);
 if(await page.locator('#plan,#clearData,#guideGrid .guide-art').count())errors.push('Removed homepage elements remain '+width);
 if(await page.locator('#guideGrid .guide').count()!==7)errors.push('Unexpected text-only guide count '+width);
 const feature=page.locator('.affiliate-editorial-card');
 if(await feature.count()!==1||!(await feature.isVisible())||await feature.locator('img').count()!==1)errors.push('Missing separate editorial feature '+width);
 await page.goto(base+'/guides/protect-your-online-identity-as-an-actor.html',{waitUntil:'domcontentloaded'});
 const affiliate=page.locator('.content a.affiliate-banner-link[data-affiliate="nordpass"]');
 if(await affiliate.count()!==1||!(await affiliate.isVisible())||await affiliate.locator("img").count()!==1||await affiliate.getAttribute('href')!=='https://www.anrdoezrs.net/click-101970860-17262576'||!(await affiliate.getAttribute('rel')).includes('sponsored')||await page.locator('.affiliate-card,.affiliate-end-link,[data-jalbum-picker]').count()!==0)errors.push('Affiliate editorial link invalid '+width);
 if(!(await page.locator('.affiliate-disclosure').isVisible())||!(await page.locator('.affiliate-disclosure').innerText()).includes('advertising'))errors.push('Affiliate disclosure missing '+width);
 if(await page.locator('article img').count()!==1||await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+3))errors.push('Unexpected hero or affiliate overflow '+width);
 console.log('Affiliate guide rendered',width,'without activating commercial link');
 await page.goto(base+'/#directory',{waitUntil:'domcontentloaded'});
 if(await page.locator('#directory-search').getAttribute('open')===null)errors.push('Legacy directory deep link did not open search '+width);
 await page.goto(base+'/journal.html',{waitUntil:'domcontentloaded'});
 if(await page.locator('main svg, main .cta').count())errors.push('Decorative Journal graphics or CTA remain '+width);
 if(await page.locator('#questionsList .qa').count()!==24)errors.push('Journal entries missing '+width);
 await page.locator('#filters button[data-filter="Headshots"]').click();
 if(!(await page.locator('#result').innerText()).startsWith('2 of 24'))errors.push('Journal topic filter failed '+width);
 await page.locator('#clear').click();
 if(!(await page.locator('#result').innerText()).startsWith('24 of 24'))errors.push('Journal topic filter reset failed '+width);
 await page.close();
}

async function checkLocaleMasthead(page,width,locale){
 const layout=await page.locator('#acting-uk-header .auk-masthead').evaluate(el=>{
  const rect=e=>e.getBoundingClientRect();
  const nav=el.querySelector('.auk-links'), logo=rect(el.querySelector('.auk-logo'));
  const chip=rect(el.querySelector('.language-chip > summary')), toggle=rect(el.querySelector('.auk-toggle'));
  const header=rect(el), links=[...nav.querySelectorAll('a')].map(rect), epsilon=1;
  const mobile=matchMedia('(max-width:1060px)').matches;
  return {overlap:mobile
   ? !toggle.width||chip.left<logo.right-epsilon||chip.right>toggle.left+epsilon||links.some(r=>r.width>0)
   : !!toggle.width||!chip.width||links.some(r=>!r.width||r.left<logo.right-epsilon||r.right>chip.left+epsilon||r.top<header.top-epsilon||r.bottom>header.bottom+epsilon),
   rows:new Set(links.map(r=>Math.round(r.top))).size, width:innerWidth, menu:rect(nav).toJSON(), logo:logo.toJSON(), chip:chip.toJSON(), toggle:toggle.toJSON(), links:links.map(r=>r.toJSON())};
 });
 if(layout.overlap)throw Error('Masthead overlaps or clips at '+locale+' '+width+'px '+JSON.stringify(layout));
 if(locale==='uk'&&width===1440&&layout.rows<2)throw Error('Long Ukrainian menu no longer wraps into rows');
}

for(const width of [390,1440]){
 const page=await browser.newPage({viewport:{width,height:900}});
 await page.route('https://actinguk-analytics.actinguk.workers.dev/**',route=>route.abort());
 await page.addInitScript(()=>Object.defineProperty(navigator,'globalPrivacyControl',{value:true,configurable:true}));
 for(const locale of ['de','fr','es','ko','zh-cn','ja','it','uk']){
  try {
   await page.goto(base+'/about/',{waitUntil:'domcontentloaded'});
   const reject=page.getByRole('button',{name:'Continue without accepting',exact:true});
   if(await reject.isVisible()) await reject.click();
   const picker=page.locator('#acting-uk-header .language-chip > summary');
   await picker.click({timeout:5000});
   await page.locator('#acting-uk-header .language-chip a[href="/'+locale+'/about/"]').click({timeout:5000});
   await page.waitForURL('**/'+locale+'/about/',{timeout:8000});
   const lang=locale==='zh-cn'?'zh-CN':locale;
   if((await page.locator('html').getAttribute('lang'))!==lang)throw Error('Wrong document language');
   const shared=page.locator('#acting-uk-header .auk-links a');
   if(await shared.count()<9 || (await shared.evaluateAll(links=>links.map(a=>a.getAttribute('href')))).some(u=>!u.startsWith('/'+locale+'/')))
     throw Error('Shared masthead points outside the selected locale');
   if((await page.locator('#acting-uk-header .auk-logo').getAttribute('href'))!=='/'+locale+'/')throw Error('Logo returns to English');
   await page.locator('main a[href="/'+locale+'/guides/"]').first().click({timeout:5000});
   await page.waitForURL('**/'+locale+'/guides/',{timeout:8000});
   if((await page.locator('html').getAttribute('lang'))!==lang)throw Error('Guides changed language');
   await checkLocaleMasthead(page,width,locale);
   if(width===1440){
    for(const intermediate of [1060,1061,1200,1920]){
     await page.setViewportSize({width:intermediate,height:900});
     await page.waitForFunction(w=>window.innerWidth===w,intermediate);
     await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
     await checkLocaleMasthead(page,intermediate,locale);
    }
    await page.setViewportSize({width,height:900});
   }
   const notice=page.locator('[data-reading-original]');
   if(await notice.count()){
    if(!((await page.locator('meta[name="robots"]').getAttribute('content'))||'').includes('noindex'))throw Error('Notice is indexable');
    if(await notice.getAttribute('href')!=='/guides/')throw Error('Explicit original link changed');
   }
   if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+3))throw Error('Locale page overflows');
   if(width===390) await page.locator('#acting-uk-header .auk-toggle').click();
   await page.locator('#acting-uk-header a[href="/'+locale+'/voice-acting-jobs/"]').click({timeout:5000});
   await page.waitForURL('**/'+locale+'/voice-acting-jobs/',{timeout:8000});
   if((await page.locator('html').getAttribute('lang'))!==lang)throw Error('Voice acting hub changed language');
   const voiceLinks=page.locator('.voice-quick a');
   if(await page.locator('.voice-jobs-sources').count())throw Error('Localized competitor panel returned');
   if(await voiceLinks.count()!==5 || !(await page.locator('#voice-listings a[href="/'+locale+'/casting-opportunities/"]').isVisible()))throw Error('Voice acting sections or local jobs link missing');
   if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+3))throw Error('Localized voice acting page overflows');
   if(await page.locator('[data-voice-rendered="true"]').count()!==1)throw Error('Localized voice overlay missing or duplicate');
   if(await page.locator('.voice-job-card:not([hidden])').count()!==Number(await page.locator('[data-voice-count]').textContent()))throw Error('Localized voice count mismatch');
   if(await page.locator('[data-agency-rendered="true"]').count()!==1)throw Error('Localized agency overlay missing or duplicate');
   if(await page.locator('.voice-agency-card:not([hidden])').count()!==Number(await page.locator('[data-agency-count]').textContent()))throw Error('Localized agency count mismatch');
   if(await page.locator('.voice-editorial-card>a').count()!==4||await page.locator('.voice-editorial-card img').count()!==4)throw Error('Localized voice editorial cards missing');
   if(await page.locator('.voice-editorial-card>a').evaluateAll((links,prefix)=>links.some(a=>!a.getAttribute('href').startsWith(prefix)), '/'+locale+'/voice-acting-jobs/'))throw Error('Wrong localized voice editorial links');


   console.log('Locale navigation',width,locale,'passed');
  } catch(e){errors.push('Locale navigation '+width+' '+locale+': '+e.message);}
 }
 try {
  await page.goto(base+'/fr/guides/actor-calendar/',{waitUntil:'domcontentloaded'});
  const form=page.locator('.calendar-filters[data-status-other]');
  if(await form.count()){
   await form.waitFor({state:'visible',timeout:8000});
   await form.locator('[data-calendar-past]').check();
   await form.locator('[data-calendar-type]').selectOption('extras');
   const events=page.locator('.calendar-event:visible');
   if(await events.count()<1||(await events.evaluateAll(rows=>rows.map(row=>row.dataset.type))).some(type=>type!=='extras'))throw Error('Wrong French calendar category');
   if(!(await form.locator('[role=status]').textContent()).match(/[0-9]/))throw Error('Missing French calendar result count');
   if(!((await events.first().locator('h3 a').getAttribute('href'))||'').startsWith('/fr/'))throw Error('Calendar event link leaves French edition');
   console.log('French Calendar interactive',width,'passed');
  }
  await page.goto(base+'/uk/#directory',{waitUntil:'domcontentloaded'});
  if(await page.locator('script[src^="/assets/home-uk-"]').count()){
   if(!(await page.locator('main .call-sheet h1').innerText()).includes('Акторська газета'))throw Error('Missing Ukrainian homepage headline');
   if(await page.locator('main .call-sheet time[datetime]').count()!==1)throw Error('Ukrainian edition has no actual publication date');
   await page.locator('#directory-search[open]').waitFor({timeout:8000});
   await page.locator('#search').fill('RADA');
   const result=page.locator('#entries .entry h3 a').first();
   if(!(await result.innerText()).includes('RADA')||!((await result.getAttribute('href'))||'').startsWith('/uk/'))throw Error('Ukrainian directory search lost result or language');
   if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+3))throw Error('Ukrainian homepage overflows');
   console.log('Ukrainian homepage interactive',width,'passed');
  }
 }catch(e){errors.push('Localized core controls '+width+': '+e.message);}
 await page.close();
}
await browser.close();
if(errors.length){console.error(errors.join('\n'));process.exit(1);}
console.log('Desktop and mobile browser smoke checks passed.');
