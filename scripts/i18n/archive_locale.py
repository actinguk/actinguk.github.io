"""Exact, reviewed locale edition of the Industry and Fringe archive desks."""
import hashlib, json, re
from datetime import date
from html import escape, unescape
from html.parser import HTMLParser
from static_locale import render as static_render

ARCHIVE_ROUTES=('/news/','/london-fringe-theatre/')
START='<!-- newsroom:articles:start -->'
END='<!-- newsroom:articles:end -->'
SCRIPT='/assets/editorial-archive.js?v=1'
LOCALE_SCRIPT='/assets/editorial-archive-locale.js'
BLOCK=re.compile(re.escape(START)+'(.*?)'+re.escape(END),re.S)
TILE=re.compile(r'<a class="tile" href="(/(?:news|london-fringe-theatre)/[a-z0-9-]+\.html)"[^>]*>.*?</a>',re.S)
CONTROL_KEYS={'count','notice','english','empty','status','more','earlier'}
MONTHS={
 'de':'Januar Februar März April Mai Juni Juli August September Oktober November Dezember',
 'fr':'janvier février mars avril mai juin juillet août septembre octobre novembre décembre',
 'es':'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre',
 'it':'gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre',
 'uk':'січня лютого березня квітня травня червня липня серпня вересня жовтня листопада грудня',
}
def digest(value):
 return hashlib.sha256(value.encode()).hexdigest()
def iso_date(value,loc):
 d=date.fromisoformat(value)
 if str(d)!=value: raise ValueError('Expected ISO publication date')
 n,m,y=d.day,d.month,d.year
 if loc=='zh-cn': return f'{y}年{m}月{n}日'
 if loc=='ja': return f'{y}年{m}月{n}日'
 if loc=='ko': return f'{y}년 {m}월 {n}일'
 month=MONTHS[loc].split()[m-1]
 if loc=='de': return f'{n}. {month} {y}'
 if loc=='es': return f'{n} de {month} de {y}'
 if loc=='fr' and n==1: return f'1er {month} {y}'
 return f'{n} {month} {y}'
class Article(HTMLParser):
 def __init__(self, text):
  super().__init__(); self.title='';self.desc='';self.alt={}
  self.feed(text);self.close()
 def handle_starttag(self, tag, attrs):
  d=dict(attrs)
  if tag=='meta':
   if d.get('property')=='og:title': self.title=d.get('content') or ''
   if d.get('name')=='description': self.desc=d.get('content') or ''
  if tag=='img' and d.get('src') and d.get('alt'):
   self.alt.setdefault(d['src'],set()).add(d['alt'])
def cut(raw):
 matches=list(BLOCK.finditer(raw))
 if raw.count(START)!=1 or raw.count(END)!=1 or len(matches)!=1:
  raise ValueError('Expected one publisher article boundary')
 m=matches[0]
 return raw[:m.start(1)]+raw[m.end(1):],m[1]
def read_cards(raw, route, rows):
 _, content=cut(raw); cards=list(TILE.finditer(content))
 if TILE.sub('',content).strip():
  raise ValueError('Unrecognized archive card markup')
 links=[m[1] for m in cards]
 relevant={k for k,v in rows.items() if k.startswith(route)}
 if len(links)!=len(set(links)) or set(links)!=relevant or not links:
  raise ValueError('Card/index route mismatch')
 return [(m[1],m[0]) for m in cards]
def shape_text(markup,label):
 hits=re.findall(label,markup,re.S)
 if len(hits)!=1: raise ValueError('Unexpected card text shape')
 return ' '.join(unescape(hits[0]).split())
def replace_one(src,pattern,render):
 out,n=re.subn(pattern,render,src,flags=re.S)
 if n!=1: raise ValueError('Unexpected archive marker or duplicate field')
 return out
def render(raw,route,locale,pack,categories,rows,localized,english,card_review,lang):
 if route not in ARCHIVE_ROUTES or pack.get('route')!=route or pack.get('locale')!=locale or pack.get('reviewed') is not True:
  raise ValueError('Missing reviewed archive shell')
 opts=pack['controls']; read=pack['read']
 if set(opts)!=CONTROL_KEYS or not isinstance(read,str) or not read.strip() or any(not isinstance(t,str) or not t.strip() for t in opts.values()):
  raise ValueError('Missing verified archive controls')
 if set(re.findall(r'\{[^{}]+\}',opts['status']))!={'{shown}','{total}'} or opts['status'].count('{shown}')!=1 or opts['status'].count('{total}')!=1:
  raise ValueError('Invalid archive status placeholders')
 shell,_=cut(raw)
 if re.findall(r'<script\b[^>]*>',shell,re.I)!=[f'<script src="{SCRIPT}" defer>', '<script src="/assets/analytics.js" defer>']:
  raise ValueError('Unexpected archive scripts')
 out=static_render(shell,pack,lang)
 ready=[]
 for path,a in read_cards(raw,route,rows):
  record=rows[path]; src=english(path); en=Article(src)
  dst=localized.get(path,{}).get(locale)
  if not dst: raise ValueError('Archive has an unreviewed or unavailable article: '+path)
  target=Article(dst)
  if not all((en.title,en.desc,target.title,target.desc)):
   raise ValueError('Incomplete canonical/localized editorial metadata: '+path)
  if shape_text(a,r'<strong>(.*?)</strong>')!=record['title'] or shape_text(a,r'<p>(.*?)</p>')!=record['description']:
   raise ValueError('Publisher card copy differs from the canonical editorial index: '+path)
  # Sometimes a dated publisher card retains older wording than the corrected article.
  # Reuse its reviewed current metadata only under a pin to both English versions.
  if (en.title,en.desc)!=(record['title'],record['description']):
   pin=digest(json.dumps([record['title'],record['description'],en.title,en.desc],ensure_ascii=False,separators=(',',':')))
   if card_review.get(path)!=pin:
    raise ValueError('Archive card needs article metadata reconciliation: '+path)
  existing_dates=re.findall(r'<time datetime="([^"]+)"',a)
  if existing_dates not in ([],[record['date']]):
   raise ValueError('Archive card publication date differs from the canonical index: '+path)
  category=categories.get(record['category'])
  if not isinstance(category,str) or not category.strip():
   raise ValueError('Archive card category has no reviewed translation: '+record['category'])
  stamp=f'<time datetime="{record["date"]}">{escape(iso_date(record["date"],locale))}</time>'
  a=replace_one(a,r'<span class="eyebrow">.*?</span>',lambda _:f'<span class="eyebrow">{escape(category)} · {stamp}</span>')
  a=replace_one(a,r'<strong>.*?</strong>',lambda _:f'<strong>{escape(target.title)}</strong>')
  a=replace_one(a,r'<p>.*?</p>',lambda _:f'<p>{escape(target.desc)}</p>')
  a=replace_one(a,r'<span class="archive-read">.*?</span>',lambda _:f'<span class="archive-read">{escape(read)}</span>')
  img=re.findall(r'<img\b[^>]*?\bsrc="([^"]+)"',a)
  if len(img)!=1 or unescape(img[0])!=record['image']['src']:
   raise ValueError('Card image differs from canonical photographic record: '+path)
  img=unescape(img[0]); alts=target.alt.get(img,set()) if img in en.alt else set()
  if len(alts)>1:raise ValueError('Ambiguous localized alt: '+path)
  alt=next(iter(alts),'')
  a=replace_one(a,r'(<img\b[^>]*?\balt=")[^"]*(")',lambda m:m[1]+escape(alt,quote=True)+m[2])
  ready.append(a)
 # The stock nav pass rewrites the exact exported same-site hrefs after successful layout checks.
 out=replace_one(out,re.escape(START+END),lambda _:START+'\n'+'\n'.join(ready)+'\n'+END)
 out=replace_one(out,r'data-archive-controls hidden',lambda _:'data-archive-controls data-archive-locale="'+escape(json.dumps({k:opts[k] for k in ('status','empty','more','earlier')},ensure_ascii=False),quote=True)+'" hidden')
 out=replace_one(out,r'<script src="'+re.escape(SCRIPT)+r'" defer></script>',lambda _:f'<script defer src="{LOCALE_SCRIPT}"></script>')
 out=replace_one(out,r'<script src="/assets/analytics\.js" defer></script>',lambda _:'')
 return out
