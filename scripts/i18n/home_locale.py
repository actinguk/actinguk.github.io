"""Render the existing Acting UK homepage with a reviewed, source-locked dictionary."""
from hashlib import sha256
from datetime import date
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit
from pathlib import Path
import argparse, json, re
from home_inventory import report, strings_data, key, START, END
from static_locale import scan
from language_navigation import localized_destination

ALLOWED_LOCALES={'de':'de','fr':'fr','es':'es','ko':'ko','zh-cn':'zh-CN','ja':'ja','it':'it','uk':'uk'}
EMPTY={
'de':'Die nächste Ausgabe in deutscher Sprache ist in Arbeit.',
'fr':'La prochaine édition en français est en préparation.',
'es':'Estamos preparando la próxima edición en español.',
'ko':'다음 한국어판을 준비 중입니다.',
'zh-cn':'下一期简体中文版正在准备中。',
'ja':'次の日本語版を準備しています。',
'it':'La prossima edizione in italiano è in preparazione.',
'uk':'Готуємо наступний випуск українською.'
}
STRIP = re.compile(r'<details class="language-chip">.*?</details>|<link\b[^>]*href="/assets/language-chip\.css[^"]*"[^>]*>|<script\b[^>]*(?:type="application/ld\+json"|src="/assets/(?:analytics(?:-[a-f0-9]+)?\.js|language-chip\.js)[^"]*")[^>]*>.*?</script>',re.S)
INDEX_SCRIPT = re.compile(r'(<script\b[^>]*\bsrc=")/assets/index\.js(?:\?[^"]*)?(")')
LOCAL_ASSET = re.compile(r'(\b(?:src|href)=")(assets/)',re.I)
UI = ['Read our guide','No matching resources. Try another search or clear the filters.','Further reading: consult the source named in the full guide.']
COUNT='{total} resources · showing {showing}'
STALE={
'de':'Dies ist die letzte geprüfte deutsche Ausgabe. Die neuere Ausgabe wird übersetzt.',
'fr':'Voici la dernière édition française relue. La plus récente est en cours de traduction.',
'es':'Esta es la última edición en español revisada. La más reciente está en traducción.',
'ko':'검토를 마친 최신 한국어판입니다. 새 호를 번역하고 있습니다.',
'zh-cn':'这是最近一期经审校的简体中文版。更新的一期正在翻译。',
'ja':'校閲済みの最新日本語版です。新しい号は翻訳中です。',
'it':'Questa è l’ultima edizione italiana revisionata. L’edizione più recente è in traduzione.',
'uk':'Це останній перевірений випуск українською. Новіший випуск перекладаємо.'
}
EDITION_TAGS={
'p':{'class'},'span':{'class'},'time':{'datetime'},'div':{'class'},'article':{'class'},
'h2':set(),'h3':set(),'h4':set(),'a':{'href'},'figure':{'class'},'figcaption':set(),
'img':{'src','alt','width','height','fetchpriority','decoding','loading'},
'ul':{'class','aria-label'},'li':set(),'section':{'class'},'aside':{'class'}
}

class EditionSnapshot(HTMLParser):
    def __init__(self,markup,canonical):
        super().__init__(convert_charrefs=True)
        self.stack=[]; self.dates=[]; self.canonical=canonical
        self.feed(markup); self.close()
        if self.stack or len(self.dates)!=1:
            raise ValueError('Archived edition has invalid markup or publication date')
    def handle_starttag(self,tag,attrs):
        allowed=EDITION_TAGS.get(tag)
        if allowed is None or any(k not in allowed or v is None for k,v in attrs) or len(dict(attrs))!=len(attrs):
            raise ValueError(f'Unsupported archived edition tag/attribute: {tag}')
        for k,v in attrs:
            if k=='href':
                link=urlsplit(v)
                if (link.scheme or link.netloc or link.query or '\\' in v or not v.startswith('/')
                    or link.path not in self.canonical):
                    raise ValueError(f'Noncanonical archived editorial link: {v}')
            if k=='src':
                image=urlsplit(v)
                allowed_local=(not image.scheme and not image.netloc and image.path.startswith('/assets/') and not image.path.endswith(('.html','.js')))
                allowed_remote=(image.scheme=='https' and bool(image.hostname) and image.username is None and image.password is None)
                if not (allowed_local or allowed_remote) or '\\' in v or any(c.isspace() or ord(c)<32 for c in v):
                    raise ValueError('Invalid archived edition image')
            if k=='datetime':
                if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',v):raise ValueError('Invalid archive edition date')
                self.dates.append(date.fromisoformat(v))
        if tag!='img':self.stack.append(tag)
    def handle_endtag(self,tag):
        if not self.stack or self.stack.pop()!=tag:
            raise ValueError('Unbalanced archived edition markup')
    def handle_decl(self,decl):raise ValueError('Unexpected declaration in archived edition')
    def unknown_decl(self,decl):raise ValueError('Unexpected declaration in archived edition')
    def handle_pi(self,data):raise ValueError('Unexpected processing instruction in archived edition')

def previous_daily(edition,current,canonical):
    markup=edition.get('snapshot')
    if (not isinstance(markup,str) or len(markup)>100000 or START in markup or END in markup
        or edition.get('sha256')!=key(markup)):
        return None
    prior=EditionSnapshot(markup,canonical).dates[0]
    found=re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})">',current)
    if not found or prior>=date.fromisoformat(found[1]):
        return None
    return markup

def split(source):
    if source.count(START)!=1 or source.count(END)!=1 or source.index(START)>=source.index(END):
        raise ValueError("Unexpected edition region")
    begin,_,rest=source.partition(START); daily,_,tail=rest.partition(END)
    return begin,daily,tail

def validated_keys(strings, translations, proper=()):
    if type(translations) is not dict or translations.keys()!=strings.keys():
        raise ValueError("Incomplete or mismatched translation coverage")
    for digest, v in translations.items():
        source=strings[digest]['en']
        if type(v) is not str or not v.strip() or len(v)>max(1000,5*len(source)) or any(ord(c)<32 for c in v):
            raise ValueError(f"Invalid translation for {source!r}")
        if source==COUNT and sorted(re.findall(r'\{\w+\}',v))!=['{showing}','{total}']:
            raise ValueError("Result count must preserve both tokens")

def render_html(text,dictionary,strict=True):
    doc,items=scan(text)
    for a,b,kind,old in reversed(items):
        k=key(old)
        if k not in dictionary:
            if strict and any(c.isalpha() for c in old):
                raise ValueError(f"Unmapped text: {old!r}")
            continue
        text=text[:a]+escape(dictionary[k],quote=kind!='text')+text[b:]
    return text

def home_inventory(html,js):
    source=STRIP.sub("",html)
    inv=report(source,js)
    # Use the exact escape-aware segment scanner for inline markup and metadata.
    begin,daily,tail=split(source)
    _,items=scan(begin+START+"\n"+END+tail)
    for a,b,kind,old in items:
        if any(c.isalpha() for c in old):
            inv['strings'].setdefault(key(old),dict(en=old,contexts=[kind]))
    return inv

def edition_inventory(daily):
    _,items=scan(daily)
    # The fragment parser only discovers text inside tags (desired for regions).
    return {key(old):dict(en=old) for _,_,kind,old in items if any(c.isalpha() for c in old) or re.search(r'\d(?:th|st|nd|rd)\b',old)}

def runtime(js,tr,locale,localpath):
    data=strings_data(js,'data')
    guides=strings_data(js,'guides')
    guidepaths=strings_data(js,'guidePaths')
    paths=strings_data(js,'resourcePaths')
    cats=strings_data(js,'categories')
    labels=sorted(set(cats)|{r[i] for r in data for i in (0,2,3)}|set(UI)|{COUNT})
    payload=dict(locale=ALLOWED_LOCALES[locale],labels={s:tr[key(s)] for s in labels},data=data,
                 summaries=[tr[key(row[5])] for row in data],
                 paths={s:localpath(path) for s,path in paths.items()},
                 guides=[[x[0],*(tr[key(s)] for s in x[1:4]),[tr[key(s)] for s in x[4]]] for x in guides],
                 guidePaths=list(map(localpath,guidepaths)),categories=cats)
    p=json.dumps(payload,ensure_ascii=True,separators=(",",":"))
    return "(function(P){'use strict';\n"+RUNTIME+"\n})("+p+");\n"

RUNTIME=r"""
const $=id=>document.getElementById(id), t=s=>P.labels[s]||s, d=document;
const normalize=s=>s.normalize('NFC').toLocaleLowerCase(P.locale).trim();
const compare=(a,b)=>a.localeCompare(b,P.locale);
const num=new Intl.NumberFormat(P.locale);
let cat='All',limit=12;
try{localStorage.removeItem('acting-saved')}catch{}
const mk=(tag,value)=>{const e=d.createElement(tag);if(value!==undefined)e.textContent=value;return e;};
const anchor=(value,href)=>{const e=mk('a',value);e.setAttribute('href',href);return e;};
const replace=(parent,items)=>parent.replaceChildren(...items);
for(const r of [...new Set(P.data.map(d=>d[2]))].sort((a,b)=>compare(t(a),t(b)))){
 const o=mk('option',t(r));o.value=r;$('region').append(o);
}
function render(){
 replace($('tabs'),P.categories.map(c=>{
  const b=mk('button',t(c));b.className='tab '+(c===cat?'active':'');b.dataset.category=c;b.setAttribute('aria-pressed',String(c===cat));return b;
 }));
 const q=normalize($('search').value),r=$('region').value,order=$('sort').value;
 let list=P.data.map((row,i)=>({row,summary:P.summaries[i]})).filter(({row,summary})=>
  (cat==='All'||row[0]===cat)&&(!r||row[2]===r)&&(!q||normalize([...row,...row.slice(0,4).map(t),summary].join(' ')).includes(q)));
 if(order!=='curated')list.sort((a,b)=>compare(a.row[1],b.row[1])*(order==='za'?-1:1));
 $('resultCount').textContent=t('{total} resources · showing {showing}').replace('{total}',num.format(list.length)).replace('{showing}',num.format(Math.min(limit,list.length)));
 const entries=list.slice(0,limit).map(({row,summary})=>{
  const card=mk('article');card.className='entry';
  const type=mk('span',[row[0],row[2],row[3]].map(t).join(' / '));type.className='type';
  const h=mk('h3'), link=anchor(row[1],P.paths[row[0]+'|'+row[1]]);link.style.fontSize='inherit';link.style.fontWeight='inherit';h.append(link);
  card.append(type,h,mk('p',summary),anchor(t('Read our guide'),P.paths[row[0]+'|'+row[1]]));return card;
 });
 if(!entries.length){const e=mk('div',t('No matching resources. Try another search or clear the filters.'));e.className='empty';entries.push(e);}
 replace($('entries'),entries);$('more').hidden=list.length<=limit;
}
function setCategory(c){cat=c;limit=12;$('search').value='';$('region').value='';render();}
$('tabs').addEventListener('click',e=>{const b=e.target.closest('[data-category]');if(b)setCategory(b.dataset.category);});
for(const id of ['search','region','sort'])$(id).addEventListener(id==='search'?'input':'change',()=>{limit=12;render();});
$('more').onclick=()=>{limit+=12;render();};$('reset').onclick=()=>{$('sort').value='curated';setCategory('All');};
d.querySelectorAll('[data-cat]').forEach(a=>a.addEventListener('click',()=>setCategory(a.dataset.cat)));
if($('menu')&&$('navlinks')){
 const close=()=>$('menu')?.setAttribute('aria-expanded','false');
 $('menu').onclick=()=>{const open=$('navlinks').classList.toggle('open');$('menu').setAttribute('aria-expanded',open);};
 $('navlinks').addEventListener('click',()=>{$('navlinks')?.classList.remove('open');close();});
}
function openGuide(i){
 const g=P.guides[i];if(!g)return;
 const eyebrow=mk('span',g[1]+' / '+g[0]);eyebrow.className='eyebrow';
 const title=mk('h2',g[2]);title.id='articleTitle';
 const list=mk('ol');list.append(...g[4].map(x=>mk('li',x)));
 replace($('articleBody'),[eyebrow,title,mk('p',g[3]),list,mk('p',t('Further reading: consult the source named in the full guide.'))]);$('article').showModal();
}
$('guideGrid').onclick=e=>{const b=e.target.closest('[data-open]');if(b)openGuide(+b.dataset.open);};
d.querySelectorAll('[data-guide]').forEach(a=>a.onclick=e=>{const path=P.guidePaths[+a.dataset.guide];if(path){e.preventDefault();location.href=path;}});
$('closeArticle').onclick=()=>$('article').close();
function openLinkedDirectory(){if(location.hash==='#directory')$('directory-search').open=true;}
window.addEventListener('hashchange',openLinkedDirectory);
openLinkedDirectory();render();
"""

def render(source,js,pack,locale,canonical):
    if locale not in ALLOWED_LOCALES or pack.get('locale')!=locale or pack.get('schema')!=1 or pack.get('reviewed') is not True:
        raise ValueError("Unreviewed or wrong locale pack")
    base=STRIP.sub("",source)
    manifest=home_inventory(source,js)
    for fld in ('shell_sha256','js_sha256'):
        if pack.get(fld)!=manifest['source'][fld]:
            raise ValueError(f"Homepage source changed: {fld}")
    trans=pack.get('translations')
    validated_keys(manifest['strings'],trans)
    before,daily,after=split(base)
    edition=pack.get('edition')
    edition_source=None
    have_current=False
    if isinstance(edition,dict) and edition.get('reviewed') is True:
        have_current=edition.get('sha256')==key(daily)
        edition_source=daily if have_current else previous_daily(edition,daily,canonical)
    if edition_source is not None:
        ed=edition['translations']
        validated_keys(edition_inventory(edition_source),ed)
        localized_daily=render_html(edition_source,ed)
        if not have_current:
            localized_daily='<p class="call-sheet-edition" role="status">'+escape(STALE[locale])+'</p>\n'+localized_daily
    else:
        # Never show stale editorial text as current, or mark a placeholder as a translated equivalent.
        localized_daily='<p class="call-sheet-edition" role="status">'+escape(EMPTY[locale])+'</p>'
    output=render_html(before+START+"\n"+END+after,trans)
    output=output.replace(START+"\n"+END,START+"\n"+localized_daily+"\n"+END)
    output=re.sub(r'(<html\b[^>]*\blang=")[^"]+',lambda m:m.group(1)+ALLOWED_LOCALES[locale],output,count=1)
    output=LOCAL_ASSET.sub(r'\1/\2',output)
    output=re.sub(r'(<meta property="og:locale" content=")[^"]+',lambda m:m[1]+ALLOWED_LOCALES[locale].replace('-','_'),output,count=1)
    def resolve(path):
        value=localized_destination(path,"/",locale,canonical)
        if not value or not value.startswith('/'+locale+'/'):raise ValueError(f"Unlocalizable runtime URL: {path}")
        return value
    localized_js=runtime(js,trans,locale,resolve)
    js_path=f"assets/home-{locale}-{sha256(localized_js.encode()).hexdigest()[:16]}.js"
    output,n=INDEX_SCRIPT.subn(lambda m:m[1]+"/"+js_path+m[2],output)
    if n!=1:raise ValueError("Expected the shared homepage script exactly once")
    if edition_source is None:
        output=re.sub(r'(<meta name="robots" content=")[^"]+',r'\g<1>noindex,follow',output,count=1)
    return output,js_path,localized_js,edition_source is not None

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('mode',choices=['extract','render'])
    a.add_argument('source',type=Path)
    a.add_argument('--stage',type=Path)
    a.add_argument('--pack',type=Path)
    a.add_argument('--output',type=Path)
    p=a.parse_args()
    raw=((p.stage or p.source)/'index.html').read_text(encoding='utf-8')
    js=(p.source/'assets/index.js').read_text(encoding='utf-8')
    if p.mode=='extract':
        m=home_inventory(raw,js);m['daily']['strings']=edition_inventory(split(raw)[1])
        print(json.dumps(m,ensure_ascii=False,indent=2))
    else:
        if not(p.pack and p.output):a.error('render requires --pack and --output')
        from inventory import inventory
        from language_navigation import localize_anchors
        canonical={r['route'] for r in inventory(p.stage or p.source)['entries']}
        pack=json.loads(p.pack.read_text(encoding='utf-8'));locale=pack['locale']
        html,path,bundle,complete=render(raw,js,pack,locale,canonical)
        for f,data in ((p.output/locale/'index.html',localize_anchors(html,'/',locale,canonical)),(p.output/path,bundle)):
            f.parent.mkdir(parents=True,exist_ok=True);f.write_text(data,encoding='utf-8')
        print(json.dumps(dict(reviewed_edition=complete,asset=path)))
