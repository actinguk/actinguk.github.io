"""Fail-closed localized companion to the English rolling London Fringe calendar."""
from datetime import date,timedelta
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import json,re
ROUTE='/london-fringe-theatre/calendar/'
TOKEN_PATH=re.compile(r'^/london-fringe-theatre/[a-z0-9-]+\.html$')
COPY='title description skip industry fringe casting follow home section policy contact quick week opening closing ukCalendar warning weekHead openingWindow closingWindow weekEmpty openingEmpty closingEmpty later unknown allCoverage run until production'.split()
GROUPS=('wk','later','unknown','opening','closing')
def text(x):
    if not isinstance(x,str) or not x.strip() or len(x)>3500 or re.search(r'[\x00-\x08\x0e-\x1f]',x): raise ValueError('missing or malformed localized text')
    return x.strip()
def strict_date(x):
    d=date.fromisoformat(x)
    if d.isoformat()!=x: raise ValueError('invalid calendar date')
    return d
class Meta(HTMLParser):
    def __init__(self,source):
        super().__init__(convert_charrefs=True); self.heading=[]; self.active=False; self.description=[]; self.h1=0; self.feed(source); self.close()
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='h1': self.h1+=1; self.active=True
        if tag=='meta' and a.get('name','').lower()=='description': self.description.append(a.get('content'))
    def handle_endtag(self,tag):
        if tag=='h1': self.active=False
    def handle_data(self,s):
        if self.active:self.heading.append(s)
def validated_metadata(page):
    p=Meta(page)
    if p.h1!=1 or len(p.description)!=1: raise ValueError('candidate article lacks unique validated title/deck')
    return text(''.join(p.heading)),text(p.description[0])
def fmt(d,p):
    y,m,dd=str(d.year),p['months'][d.month-1],str(d.day)
    return p['date'].format(y=y,m=m,d=dd)
def assert_format(pattern,tokens):
    if not isinstance(pattern,str) or set(re.findall(r'\{(.*?)\}',pattern))!=set(tokens): raise ValueError('bad localized field template')
    if '{' in re.sub(r'\{[a-z]+\}','',pattern) or '}' in re.sub(r'\{[a-z]+\}','',pattern): raise ValueError('bad template braces')
def render(model,p,locale,html_lang,ready_article_html):
    if p.get('route')!=ROUTE or p.get('schema')!=1 or p.get('locale')!=locale or p.get('reviewed') is not True: raise ValueError('unreviewed or mismatched calendar locale pack')
    if model.get('schema')!=1 or not isinstance(p.get('copy'),dict) or set(p['copy'])!=set(COPY) or not isinstance(p.get('categories'),dict) or not isinstance(p.get('months'),list) or len(p['months'])!=12: raise ValueError('incomplete controls, categories or months')
    c={k:text(v) for k,v in p['copy'].items()}; [text(v) for v in p['months']]
    for key,tokens in [('date','ymd'),('range',('start','end'))]:
        assert_format(p.get(key),tokens)
    for key in ('openingWindow','closingWindow','run','until'):
        assert_format(c[key],('span',))
    d,end=strict_date(model['day']),strict_date(model['end'])
    if end!=d+timedelta(days=6): raise ValueError('inconsistent schedule horizon')
    ev={}
    for name in GROUPS:
        group=model[name]
        if not isinstance(group,list): raise ValueError('malformed date group')
        seen=set()
        for row in group:
            route=row.get('url','')
            if not TOKEN_PATH.fullmatch(route) or route in seen: raise ValueError('unexpected or duplicate calendar article')
            seen.add(route)
            if route in ev:
                if row!=ev[route][0]: raise ValueError('inconsistent production across calendar groups')
                continue
            if route not in ready_article_html: raise ValueError('localized production not ready: '+route)
            j=route, row.get('source','')
            u=urlsplit(j[1]);
            if u.scheme!='https' or not u.netloc or u.username or u.password: raise ValueError('invalid official production source: '+route)
            if row.get('category') not in p['categories']: raise ValueError('unreviewed event category: '+str(row.get('category')))
            venue=text(row.get('venue')); category=text(p['categories'][row['category']])
            a=strict_date(row['startDate']) if row.get('startDate') else None; z=strict_date(row['endDate'])
            if z<d or (a and a>z) or strict_date(row['date'])>d: raise ValueError('expired production or invalid dates: '+route)
            head,deck=validated_metadata(ready_article_html[route])
            span=p['range'].format(start=fmt(a,p),end=fmt(z,p)) if a else fmt(z,p)
            run=c['run' if a else 'until'].format(span=span)
            ev[route]=(row,'<article class="tile"><span class="eyebrow">'+escape(venue)+' · '+escape(category)+'</span><h3><a href="'+escape(route)+'">'+escape(head)+'</a></h3><p>'+escape(deck)+'</p><p>'+escape(run)+'</p><p><a href="'+escape(j[1])+'" target="_blank" rel="noopener noreferrer">'+escape(c['production'])+'</a></p></article>')
    # Independently verify the group semantics (including monthly/year rollover).
    for name, pred in [('wk',lambda a,z:bool(a and a<=end)),('later',lambda a,z:bool(a and a>end)),('unknown',lambda a,z:not a),('opening',lambda a,z:bool(a and d<=a<=end)),('closing',lambda a,z:bool(a and a<=end and z<=end))]:
        expected={k for k,(e,_) in ev.items() if pred(strict_date(e['startDate']) if e.get('startDate') else None,strict_date(e['endDate']))}
        if expected!={e['url'] for e in model[name]}: raise ValueError('inconsistent schedule group: '+name)
    def E(k):return escape(c[k])
    def link(route,key):return f'<a href="{route}">{E(key)}</a>'
    def grid(g,e):
        return '<div class="links-grid">'+''.join(ev[r['url']][1] for r in model[g])+'</div>' if model[g] else f'<p>{E(e)}</p>'
    span=p['range'].format(start=fmt(d,p),end=fmt(end,p))
    def view(id,k,window,g,e):
        intro=f'<p>{escape(window)}</p>' if window else ''
        return f'<section id="{id}" class="calendar-view" aria-labelledby="{id}-title"><h2 id="{id}-title">{E(k)}</h2>{intro}{grid(g,e)}</section>'
    extra_groups=(('opening-later','later'),('other-current-coverage','unknown'))
    extras=''.join(view(id,k,'',k,'weekEmpty') for id,k in extra_groups if model[k])
    views=view('this-week','weekHead',span+'.','wk','weekEmpty')+view('opening-soon','opening',c['openingWindow'].format(span=span),'opening','openingEmpty')+view('last-chance','closing',c['closingWindow'].format(span=span),'closing','closingEmpty')+extras
    nav=link('/news/','industry')+link('/london-fringe-theatre/','fringe')+link('/casting/','casting')+link('/follow/','follow')
    jump=link('#this-week','week')+link('#opening-soon','opening')+link('#last-chance','closing')+''.join(link('#'+id,k) for id,k in extra_groups if model[k])
    return f'''<!doctype html>
<html lang="{escape(html_lang)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E('title')} | Acting UK</title><meta name="description" content="{E('description')}"><link rel="canonical" href="https://actinguk.com{ROUTE}"><meta name="robots" content="index,follow,max-image-preview:large"><link rel="stylesheet" href="/assets/article.css"><link rel="stylesheet" href="/assets/fringe-calendar.css"><link rel="alternate" type="application/rss+xml" title="Acting UK News" href="/rss.xml"></head><body>{link('#main','skip')}<header><div class="wrap nav"><a class="logo" href="/">Acting<span> UK</span></a><nav class="navlinks">{nav}</nav></div></header><main class="wrap" id="main"><nav class="crumb">{link('/','home')} › <span aria-current="page">{E('title')}</span></nav><section class="hero"><span class="eyebrow">{E('section')}</span><h1>{E('title')}</h1><p class="lead">{E('description')}</p></section><section class="section"><nav class="calendar-links" aria-label="{E('quick')}">{jump}</nav><p>{link('/guides/actor-calendar/','ukCalendar')}</p><p>{E('warning')}</p><div class="calendar-views">{views}</div><p>{link('/london-fringe-theatre/','allCoverage')}</p></section></main><footer class="wrap footer"><a class="logo" href="/">Acting<span> UK</span></a><div>{link('/editorial-policy/','policy')} · {link('/contact/','contact')} · {link('/follow/','follow')}</div></footer></body></html>
'''.replace('<a href="#main">','<a class="skip" href="#main">',1)
