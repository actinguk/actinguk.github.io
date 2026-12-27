import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import fs from 'node:fs';
const path='/guides/protect-your-online-identity-as-an-actor.html';
const href='https://www.anrdoezrs.net/click-101970860-17262576';
const source=fs.readFileSync(new URL('../assets/analytics.js',import.meta.url),'utf8');
const track=source.split('  // Count genuine affiliate CTA activations only after analytics opt-in.')[1].split('  function reconcile() {')[0];
function harness({active=true,consent='allow',webdriver=false,pathname=path}={}){
  const events=[],listeners={};
  class El{
    constructor(url=href,affiliate='nordpass',placement='article-inline'){this.url=url;this.dataset={affiliate,placement};}
    closest(){return this;}
    getAttribute(){return this.url;}
  }
  const document={documentElement:{lang:'en-GB'},addEventListener:(type,fn)=>listeners[type]=fn};
  const window={gtag:(...args)=>events.push(args)};
  vm.runInNewContext(track,{active,inPageChoice:undefined,choice:()=>consent,document,window,Element:El,navigator:{webdriver},location:{pathname}});
  return {events,El,click:(target=new El(),type='click',button=0,isTrusted=true)=>listeners[type]({target,type,button,isTrusted})};
}
test('only trusted, consented clicks to exact CTA on the article or translated route count',()=>{
  for(const p of [path,'/de'+path,'/zh-cn'+path]){
    const h=harness({pathname:p});
    h.click();h.click(new h.El(),'auxclick',1);
    assert.equal(h.events.length,2);
    assert.equal(h.events[0][0],'event');assert.equal(h.events[0][1],'affiliate_click');
    assert.deepEqual(JSON.parse(JSON.stringify(h.events[0][2])),{advertiser:'nordpass',placement:'article-inline',language:'en-GB'});
    h.click(new h.El(),'click',0,false);
    h.click(new h.El(),'auxclick',2);
    h.click(new h.El('https://nordpass.com/'));
    h.click(new h.El(href,'other','article-inline'));
    h.click(new h.El(href,'nordpass','elsewhere'));
    assert.equal(h.events.length,2);
  }
});
test('no affiliate events for inactive/denied, webdriver or unrelated pages',()=>{
  for(const state of [{active:false},{consent:'reject'},{consent:null},{webdriver:true},{pathname:'/'}]){
    const h=harness(state);h.click();assert.equal(h.events.length,0);
  }
});
