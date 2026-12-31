#!/usr/bin/env python3
"""Build reviewed regional collections from the post-expiry national Jobs register.

No new listing, salary, deadline or eligibility is inferred here. Unknown/ambiguous
locations are held for editorial review. National and remote records stay on Jobs.
"""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import datetime, timezone
import html
import importlib.util
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

BASE = 'https://actinguk.com'
ROOT = '/regional-casting/'
JOBS = '/casting-opportunities/'
LANG = {'en':'en-GB','de':'de','fr':'fr','es':'es','it':'it','uk':'uk','ja':'ja','ko':'ko','zh-cn':'zh-CN'}
NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'
XHTML = 'http://www.w3.org/1999/xhtml'
CARD_RE = re.compile(r'<article\b([^>]*\bdata-job-kind="(?:job|casting)"[^>]*)>.*?</article>',re.S)
NOINDEX = re.compile(r'<meta\b[^>]*(?:name="(?:robots|googlebot|bingbot)")[^>]*\bnoindex\b[^>]*>',re.I)


def esc(s): return html.escape(str(s), quote=True)
def read(path): return json.loads(path.read_text(encoding='utf-8'))
def locale_path(locale, route): return route if locale == 'en' else '/' + locale + route
def path_at(site, locale, route): return site / (locale_path(locale,route).strip('/') + '/index.html')
def ancestors(key, parents):
    chain=[]
    while key is not None:
        if key in chain: raise ValueError('Cyclic geographic hierarchy')
        chain.insert(0,key); key=parents[key]
    if chain[0] != 'uk': raise ValueError('Geographic hierarchy not rooted in UK')
    return chain

def route_for(key, parents):
    return ROOT + ''.join(k+'/' for k in ancestors(key,parents)[1:])


def model(source):
    region_dir=source/'content/regions'; areas=read(region_dir/'areas.json'); parents=areas['parents']; locations=areas['locations']; resources=read(region_dir/'resources.json')
    if set(locations)!=set(parents)-{'uk'} or set(resources)!=set(parents): raise ValueError('Missing reviewed area mapping or resources')
    for key in parents:
        if not re.fullmatch(r'[a-z]+(?:-[a-z]+)*',key): raise ValueError('Unsafe slug')
        ancestors(key,parents)
        links=resources[key]
        if len(links)<2 or len({r['url'] for r in links})!=len(links): raise ValueError('Thin local resource list or duplicate: '+key)
        for r in links:
            u=urlsplit(r['url'])
            if u.scheme!='https' or not u.hostname or u.username or u.password or r['kind'] not in {'theatre','agency','network','news'} or not r['name'] or not r.get('verifiedOn') or not str(r.get('purpose','')).startswith('purpose_'): raise ValueError('Invalid verified regional resource')
    translations={l:read(region_dir/(l+'.json')) for l in LANG}
    en=translations['en']
    for l,d in translations.items():
        if set(d)!=set(en) or set(d['labels'])!=set(en['labels']) or set(d['places'])!=set(parents): raise ValueError('Incomplete reviewed regional locale '+l)
        for key in parents:
            p=d['places'][key]
            if set(p)!=set(en['places'][key]) or any(not isinstance(v,str) or not v.strip() for v in p.values()): raise ValueError('Incomplete area locale '+l+'/'+key)
        if any(r['purpose'] not in d['labels'] for rows in resources.values() for r in rows): raise ValueError('Missing resource purpose translation '+l)
        if any(not isinstance(v,str) or not v.strip() for v in d['labels'].values()): raise ValueError('Incomplete labels '+l)
    by_location={}
    for area,values in locations.items():
        if len(set(values))!=len(values): raise ValueError('Duplicate location mapping '+area)
        for value in values: by_location.setdefault(value,set()).add(area)
    return parents,resources,translations,by_location


def area_members(records, parents, by_location):
    """Exact string mapping; a city contributes to its parent path, not sibling cities."""
    direct={k:set() for k in parents}; members={k:set() for k in parents}
    for r in records:
        if r['kind'] not in {'casting','job'}: continue
        for k in by_location.get(r['location'],set()):
            direct[k].add(r['id'])
            for a in ancestors(k,parents): members[a].add(r['id'])
    return direct,members


def attr(raw,key):
    m=re.search(r'\b'+re.escape(key)+r'="([^"]+)"',raw)
    return html.unescape(m[1]) if m else None

def card_data(raw, now, locations, locale, local_place):
    result={}
    match=re.search(r'<section\b[^>]*\bid="paid-opportunities"[^>]*>.*?</section>',raw,re.S)
    if not match: raise ValueError('Regional generation requires the rendered Jobs register')
    for m in CARD_RE.finditer(match[0]):
        attrs=m[1]; id_=attr(attrs,'id'); expires=attr(attrs,'data-job-expires'); kind=attr(attrs,'data-job-kind')
        if not id_ or not expires or expires<=now: continue
        sm=re.search(r'<summary>(.*?)</summary>',m[0],re.S)
        if not sm: continue
        meta=re.search(r'<span class="opportunity-meta">(.*?)</span>\s*</summary>',m[0],re.S)
        title=re.search(r'<span class="opportunity-head"><strong>(.*?)</strong>(.*?)</span><span class="opportunity-meta">',sm[0],re.S)
        if not meta or not title: continue
        if id_ not in locations: continue
        # Both fields already carry reviewed locale text from the Jobs renderer.
        if id_ in result: raise ValueError('Duplicate active listing '+id_)
        result[id_]=(expires,kind,title[1]+title[2],meta[1],local_place(locations[id_],locale))
    return result


def shell_parts(raw):
    before=re.search(r'<body\b[^>]*>(.*?)<main\b',raw,re.S); after=re.search(r'</main>\s*(<footer\b.*?</footer>)',raw,re.S)
    if not before or not after: raise ValueError('Missing shared regional page shell')
    return before[1],after[1]

def link(href,label,external=False):
    return f'<a href="{esc(href)}"'+(' target="_blank" rel="noopener noreferrer"' if external else '')+'>'+esc(label)+'</a>'


def filtered_board(board, ids, source_urls, now):
    match=re.search(r'<section\b[^>]*\bid="paid-opportunities"[^>]*>.*?</section>',board,re.S)
    if not match: raise ValueError('Missing national Jobs structure')
    counts={'paid':0,'casting':0,'job':0,'closing48':0}
    seen=set()
    timestamp=datetime.fromisoformat(now.replace('Z','+00:00'))
    apply_re=re.compile(r'<a\b[^>]*\bclass="opportunity-apply"[^>]*>')
    def filter_card(m):
        attrs=m[1]; id_=attr(attrs,'id'); cutoff=attr(attrs,'data-job-expires'); kind=attr(attrs,'data-job-kind')
        if id_ not in ids or not cutoff or cutoff<=now: return ''
        if id_ in seen: raise ValueError('Duplicate regional job '+id_)
        seen.add(id_);counts['paid']+=1;counts[kind]+=1
        if kind=='casting' and attr(attrs,'data-job-closing')=='true':
            delta=(datetime.fromisoformat(cutoff.replace('Z','+00:00'))-timestamp).total_seconds()
            if 0<delta<=48*3600: counts['closing48']+=1
        # Reuse the exact reviewed canonical card, including disclosure and all source details.
        # The regional apply link must point straight to the original source in a new tab.
        source=source_urls[id_]
        opening=f'<a class="opportunity-apply" href="{esc(source)}" target="_blank" rel="noopener noreferrer">'
        card,n=apply_re.subn(lambda _:opening,m[0])
        if n!=1: raise ValueError('Missing or duplicated apply link in '+id_)
        return card
    section=CARD_RE.sub(filter_card,match[0])
    if seen!=ids: raise ValueError('Regional card membership mismatch')
    section=re.sub(r'(<span\b[^>]*\bdata-job-count-for="(paid|casting|job|closing48)"[^>]*>)\d+(</span>)',lambda m:m[1]+str(counts[m[2]])+m[3],section)
    if not counts['paid']: section=section.replace('<p id="paid-filter-empty" hidden>','<p id="paid-filter-empty">')
    return section


def render_page(area, locale, parents, resources, copy, board, cards, direct, all_members, checked, source_urls, now):
    cfg=copy['places'][area]; labels=copy['labels']; route=route_for(area,parents); localroute=locale_path(locale,route); url=BASE+localroute
    chain=ancestors(area,parents); siblings=[k for k,p in parents.items() if p==area]
    shell,foot=shell_parts(board)
    # Keep masthead identical. Change only the language chip destinations for the new route.
    shell=re.sub(r'<details class="language-chip">.*?</details>',lambda m: re.sub(r'href="(/(?:[a-z-]+/)?casting-opportunities/)"',lambda a:'href="'+a[1].replace(JOBS,route)+'"',m[0]),shell,count=1,flags=re.S)
    canonical=f'<link rel="canonical" href="{esc(url)}">'
    alternate=[('x-default',BASE+route)]+[(lang,BASE+locale_path(l,route)) for l,lang in LANG.items()]
    alternates=''.join(f'<link rel="alternate" hreflang="{lang}" href="{esc(u)}">' for lang,u in alternate)
    crumb=[]; schema_crumb=[]
    for i,key in enumerate(chain,1):
        name=copy['places'][key]['name']; target=locale_path(locale,route_for(key,parents)); crumb.append(link(target,name) if key!=area else '<span aria-current="page">'+esc(name)+'</span>'); schema_crumb.append({'@type':'ListItem','position':i,'name':name,'item':BASE+target})
    schema={'@context':'https://schema.org','@graph':[{'@type':'CollectionPage','name':cfg['title'],'description':cfg['description'],'url':url,'inLanguage':LANG[locale],'publisher':{'@type':'Organization','name':'Acting UK','url':BASE+'/' }},{'@type':'BreadcrumbList','itemListElement':schema_crumb}]}
    metainfo=f'<meta name="description" content="{esc(cfg["description"])}"><meta name="robots" content="index,follow,max-image-preview:large"><meta property="og:type" content="website"><meta property="og:title" content="{esc(cfg["title"])}"><meta property="og:description" content="{esc(cfg["description"])}"><meta property="og:url" content="{esc(url)}"><meta property="og:site_name" content="Acting UK">'
    head=f'<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#E6EFF0"><title>{esc(cfg["title"])} | Acting UK</title>{metainfo}{canonical}{alternates}<link rel="stylesheet" href="/assets/article.css"><link rel="stylesheet" href="/assets/opportunities.css"><link rel="stylesheet" href="/assets/language-chip.css?v=underline-sdr-1"><script src="/assets/language-chip.js?v=editions-1" defer></script><script type="application/ld+json">{json.dumps(schema,ensure_ascii=False).replace("<",chr(92)+"u003c")}</script>'
    body=f'<main class="wrap" id="main"><nav class="crumb">{" › ".join(crumb)}</nav><section class="hero"><span class="eyebrow">{esc(labels["home"])}</span><h1>{esc(cfg["title"])}</h1><p class="lead">{esc(cfg["intro"])}</p></section>'
    if area!='uk':
        # The selected region is visibly identified; use the same four filters, counts, cards,
        # accordion interaction and direct-source application links as on the main Jobs board.
        active_ids=set(all_members[area]) & set(cards)
        body=body.replace('</section>',f'<p class="regional-current-area" aria-current="location">{esc(cfg["name"])}</p></section>',1)
        body+=filtered_board(board,active_ids,source_urls,now)
        body+=f'<section class="section"><p>{esc(labels["method"])}</p><p>{esc(labels["updated"])}: <time datetime="{esc(checked)}">{esc(checked)}</time></p></section>'
    if siblings:
        body+=f'<section class="section"><h2>{esc(labels["scope"] if area=="uk" else labels["children"])}</h2><div class="links-grid">'
        for sibling in siblings:
            name=copy['places'][sibling]['name']; route_child=locale_path(locale,route_for(sibling,parents)); body+=f'<article class="tile"><h3>{link(route_child,name)}</h3><p>{esc(copy["places"][sibling]["description"])}</p></article>'
        body+='</div></section>'
    if area=='uk': body+=f'<section class="section"><p>{esc(labels["national_note"])}</p><p>{esc(labels["more"])}</p></section>'
    body+=f'<section class="section"><h2>{esc(labels["resources"])}</h2><p>{esc(labels["resource_note"])}</p><ul>'
    for r in resources[area]: body+=f'<li>{link(r["url"],r["name"],True)} — {esc(labels[r["purpose"]])}</li>'
    body+=f'</ul></section><section class="section"><p>{link(locale_path(locale,JOBS),labels["all_jobs"])}</p>'
    if area!='uk': body+=f'<p>{link(locale_path(locale,route_for(parents[area],parents)),labels["parent"])}</p>'
    body+='</section></main>'
    return '<!doctype html>\n<html lang="'+LANG[locale]+'"><head>'+head+'</head><body>'+shell+body+foot+'<script src="/assets/jobs-expiry.js" defer></script><script src="/assets/analytics.js" defer></script></body></html>\n'


def insert_entry(raw, locale, label):
    href=locale_path(locale,ROOT)
    if f'href="{href}"' in raw: return raw
    match=re.search(r'(<p\b[^>]*\bclass="lead"[^>]*>.*?</p>)',raw,re.S)
    if not match: raise ValueError('No contextual entry point')
    return raw[:match.end()]+'<p class="regional-contextual-link">'+link(href,label)+'</p>'+raw[match.end():]


def generate(source,site,now):
    parents,resources,copies,by_location=model(source)
    data=read(source/'content/jobs/opportunity-batch.json'); direct,members=area_members(data['records'],parents,by_location)
    locations={r['id']:r['location'] for r in data['records']}
    source_urls={r['id']:r['url'] for r in data['records']}
    for key, source_url in source_urls.items():
        u=urlsplit(source_url)
        if u.scheme!='https' or not u.hostname or u.username or u.password:
            raise ValueError('Invalid verified application URL '+key)

    spec=importlib.util.spec_from_file_location('regional_shared_jobs_renderer',source/'scripts/render-opportunity-batch.py'); shared=importlib.util.module_from_spec(spec); spec.loader.exec_module(shared)
    boards={}
    # All-or-nothing: no translated doorway/English substitute on language-layer failure.
    for l in LANG:
        path=path_at(site,l,JOBS)
        if not path.is_file(): print('Regional pages held: missing reviewed Jobs locale',l); return 0
        raw=path.read_text(encoding='utf-8')
        if NOINDEX.search(raw) or 'data-au-jobs-unavailable="true"' in raw: print('Regional pages held: untranslated Jobs locale',l); return 0
        boards[l]=(path,raw,card_data(raw,now,locations,l,shared.local_place))
    if any(set(b[2])!=set(boards['en'][2]) for b in boards.values()): raise ValueError('Regional catalogue locale mismatch')
    prepared={}; entries={}; counts=Counter()
    for l,(boardpath,raw,cards) in boards.items():
        for key in parents:
            route=route_for(key,parents); target=path_at(site,l,route)
            prepared[target]=render_page(key,l,parents,resources,copies[l],raw,cards,direct,members,data['checked'],source_urls,now);counts[l]+=1
        entries[boardpath]=insert_entry(raw,l,copies[l]['labels']['entry'])
        # Supplement the existing casting resource page without changing global navigation.
        p=path_at(site,l,'/casting/')
        if p.is_file():
            original=p.read_text(encoding='utf-8')
            if not NOINDEX.search(original): entries[p]=insert_entry(original,l,copies[l]['labels']['entry'])
    sitemap=ET.Element(f'{{{NS}}}urlset'); ET.register_namespace('',NS);ET.register_namespace('xhtml',XHTML)
    for key in parents:
        route=route_for(key,parents)
        for l in LANG:
            row=ET.SubElement(sitemap,f'{{{NS}}}url');ET.SubElement(row,f'{{{NS}}}loc').text=BASE+locale_path(l,route)
            for lang,u in [('x-default',BASE+route)]+[(lang,BASE+locale_path(k,route)) for k,lang in LANG.items()]: ET.SubElement(row,f'{{{XHTML}}}link',{'rel':'alternate','hreflang':lang,'href':u})
    ET.indent(sitemap,space='  ')
    # No source sitemap modifications; publish a dedicated sitemap only when all locales are ready.
    for p,raw in prepared.items(): p.parent.mkdir(parents=True,exist_ok=True);p.write_text(raw,encoding='utf-8')
    for p,raw in entries.items(): p.write_text(raw,encoding='utf-8')
    (site/'regional-sitemap.xml').write_bytes(ET.tostring(sitemap,encoding='utf-8',xml_declaration=True)+b'\n');robots=site/'robots.txt';original=robots.read_text(encoding='utf-8'); line='Sitemap: '+BASE+'/regional-sitemap.xml'
    if line not in original: robots.write_text(original.rstrip()+'\n'+line+'\n',encoding='utf-8')
    print('Regional collections:',dict(counts),'total',len(prepared)); print('Active mapped inventory:', {k:sum(i in boards['en'][2] for i in members[k]) for k in parents}); return len(prepared)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--site',type=Path,required=True);p.add_argument('--now');args=p.parse_args();generate(args.source,args.site,args.now or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
