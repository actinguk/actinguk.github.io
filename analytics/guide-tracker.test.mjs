import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import fs from 'node:fs';
const source=fs.readFileSync(new URL('../assets/analytics.js',import.meta.url),'utf8')
  .split('/* Acting UK analytics: no cookies or persistent IDs. Public tracking only. */')[1]
  .split('/* Optional GA4.')[0];
const markup=fs.readFileSync(new URL('../journal/acting-headshots-london.html',import.meta.url),'utf8');
const location='/journal/acting-headshots-london.html';
function tracker({path=location,gpc=false,webdriver=false,hasGallery=true,visible=true,hasObserver=true,hasPortrait=false,query=""}={}){
  const reports=[],winEvents={},docEvents={},obs=[];
  class FakeElement {
    constructor(hostname='www.kirill.co.uk',kind){this.hostname=hostname;this.href='https://'+hostname+'/';this.dataset={headshotLink:kind};this.img={};}
    closest(){return this;}
    querySelector(){return this.img;}
  }
  class FakeBlob {constructor([fragment]){this.fragment=fragment;}}
  class FakeIO {
    constructor(cb,options){this.cb=cb;this.options=options;this.targets=[];obs.push(this);}
    observe(target){this.targets.push(target);}
    unobserve(target){this.targets=this.targets.filter(t=>t!==target);}
    disconnect(){this.targets=[];}
  }
  const first=new FakeElement(),second=new FakeElement(),price=new FakeElement('www.kirill.co.uk','prices'),portfolio=new FakeElement('www.kirill.co.uk','portfolio'),faq=new FakeElement(),bad=new FakeElement('elsewhere.test','prices');
  const portrait={querySelectorAll:()=>[first,second]};
  const document={referrer:'',visibilityState:visible?'visible':'hidden',querySelector:q=>hasPortrait&&q===".portrait-feature"?portrait:null,
    querySelectorAll:()=>hasGallery?[first,second]:[],
    addEventListener(type,fn){(docEvents[type]??=[]).push(fn);},
    removeEventListener(type,fn){docEvents[type]=docEvents[type].filter(f=>f!==fn);}};
  const window=hasObserver?{IntersectionObserver:FakeIO}:{};
  vm.runInNewContext(source,{document,window,location:{pathname:path,href:'https://actinguk.com'+path+query},
    navigator:{globalPrivacyControl:gpc,webdriver,sendBeacon:(url,body)=>reports.push(JSON.parse(body.fragment))},
    addEventListener(type,fn){winEvents[type]=fn;},IntersectionObserver:FakeIO,Blob:FakeBlob,URL,Element:FakeElement,HTMLAudioElement:class{}});
  const clicks=(target,type='click',button=0,trusted=true)=>(docEvents[type]??[]).forEach(f=>f({type,target,button,isTrusted:trusted}));
  const show=(ratio=.5)=>obs[0]?.cb([{isIntersecting:true,intersectionRatio:ratio}]);
  const types=()=>reports.map(r=>r.type);
  const reveal=()=>{document.visibilityState='visible';(docEvents.visibilitychange??[]).slice().forEach(f=>f());};
  return {first,second,price,portfolio,faq,bad,clicks,show,reveal,types,obs};
}
test('guide HTML has distinct tagged price and text portfolio links',()=>{
  assert.match(markup,/data-headshot-link="prices"/);
  assert.match(markup,/data-headshot-link="portfolio"/);
  assert.match(markup,/class="portfolio-preview"/);
});
test('half a visible photo counts once and the two images share one impression per page',()=>{
  const t=tracker();
  assert.deepEqual(t.types(),['pageview','headshot_guide_view']);
  assert.equal(t.obs[0].targets.length,2);
  t.show(.49);assert.equal(t.types().length,2);
  t.show();t.show();assert.deepEqual(t.types(),['pageview','headshot_guide_view','headshot_gallery_view']);
  assert.equal(t.obs[0].targets.length,0);
});
test('distinct price and portfolio links do not increment gallery click; legacy counter remains',()=>{
  const t=tracker();t.clicks(t.price);t.clicks(t.price);t.clicks(t.portfolio);t.clicks(t.faq);t.clicks(t.bad);
  assert.deepEqual(t.types(),['pageview','headshot_guide_view','headshot_click','headshot_price_click','headshot_click','headshot_click','headshot_portfolio_click','headshot_click']);
});
test('click without an observer implies exposure once, including middle-click and keyboard',()=>{
  const t=tracker({hasObserver:false});t.clicks(t.first,'auxclick',2);t.clicks(t.first,'auxclick',1);t.clicks(t.second);
  assert.deepEqual(t.types(),['pageview','headshot_guide_view','headshot_click','headshot_gallery_view','headshot_gallery_click','headshot_click']);
});
test('hidden preloading does not count as seeing; theme reflow and synthetic events do not inflate measurement',()=>{
  const t=tracker({visible:false}); t.show();t.clicks(t.first,'click',0,false);
  assert.deepEqual(t.types().filter(x=>x.startsWith('headshot_gallery')),[]);
  t.reveal();t.show();assert.equal(t.types().filter(x=>x==='headshot_gallery_view').length,1);
});
test('private preference, automated browser, unrelated pages and translation placeholder stay out of the funnel',()=>{
  const a=tracker({gpc:true}), b=tracker({webdriver:true}), c=tracker({path:'/'}), d=tracker({path:'/zh-cn'+location,hasGallery:false}), e=tracker({path:'/uk'+location});
  assert.deepEqual(a.types(),[]);assert.deepEqual(b.types(),[]);
  assert.deepEqual(c.types(),['pageview']);assert.deepEqual(d.types(),['pageview']);
  assert.deepEqual(e.types(),['pageview','headshot_guide_view']);
});

test('home portraits count only a visible impression and one genuine click',()=>{
 const t=tracker({path:'/zh-cn/',hasPortrait:true,visible:false});
 t.show(); t.clicks(t.first,'click',0,false);
 assert.deepEqual(t.types(),['pageview']);
 t.reveal(); t.show(.49); t.show(); t.show(); t.clicks(t.first); t.clicks(t.second);
 assert.equal(t.types().filter(x=>x==='home_portrait_impression').length,1);
 assert.equal(t.types().filter(x=>x==='home_portrait_click').length,1);
 assert.equal(t.types().filter(x=>x==='headshot_gallery_view').length,0);
});
test('QA sessions and non-home portrait markup cannot produce homepage impressions',()=>{
 const qa=tracker({path:'/',hasPortrait:true,query:'?au_analytics_test=1'});
 qa.show(); qa.clicks(qa.first);
 assert.deepEqual(qa.types(),[]);
 const article=tracker({path:'/news/test.html',hasPortrait:true});
 article.show(); article.clicks(article.first);
 assert.equal(article.types().filter(x=>x.startsWith('home_portrait_')).length,0);
});

test('genuine internal navigation counts each of Jobs and calendars only once per source page',()=>{
 const t=tracker({path:'/de/'});
 const make=(href)=>Object.assign(new t.first.constructor("actinguk.com"),{href});
 const jobs=make('https://actinguk.com/de/casting-opportunities/');
 const calendar=make('https://actinguk.com/de/guides/actor-calendar/');
 const outside=make('https://example.com/de/casting-opportunities/');
 t.clicks(jobs,'click',0,false); t.clicks(jobs); t.clicks(jobs); t.clicks(calendar,'auxclick',1); t.clicks(outside);
 assert.deepEqual(t.types(),['pageview','section_navigation','section_navigation']);
});
