"""Install inert, zero-layout AdSense placement markers. Never loads or renders ads."""
from pathlib import Path
from html.parser import HTMLParser
from collections import Counter
import argparse, json, re

LANGS={'de','es','fr','it','ja','ko','uk','zh-cn'}
EXCLUDED={'404.html','contact','privacy','share-your-news','statistics','authors','editorial-policy','directory-methodology','about','follow'}
MARKER_RE=re.compile(r'<!-- actinguk-ad-slot: (?:paragraph-2|section-boundary|review-required); state=disabled -->')
VOID=set('area base br col embed hr img input link meta param source track wbr'.split())
class Page(HTMLParser):
    def __init__(self,raw):
        super().__init__(convert_charrefs=False); self.raw=raw; self.starts=[0]+[x.end() for x in re.finditer('\n',raw)];self.stack=[];self.nodes=[];self.noindex=False;self.feed(raw);self.close()
    def pos(self):
        n,c=self.getpos();return self.starts[n-1]+c
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs);cls=set((attrs.get('class') or '').split())
        if tag=='meta' and (attrs.get('name') or '').lower() in ('robots','googlebot') and 'noindex' in (attrs.get('content') or '').lower():self.noindex=True
        if tag in VOID:return
        parent=self.stack[-1] if self.stack else None
        node={'tag':tag,'class':cls,'id':attrs.get('id'),'parent':parent,'main':tag=='main' or bool(parent and parent['main']),'text':0,'end':None,'start':self.pos()};self.stack.append(node);self.nodes.append(node)
    def handle_startendtag(self,tag,attrs):
        if tag in VOID:self.handle_starttag(tag,attrs)
    def handle_data(self,data):
        count=len(''.join(data.split()))
        for n in self.stack:
            if n['tag']=='p':n['text']+=count
    def handle_entityref(self,name):self.handle_data('x')
    def handle_charref(self,name):self.handle_data('x')
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i]['tag']==tag:
                n=self.stack[i];n['end']=self.raw.index('>',self.pos())+1;n['close']=self.pos();del self.stack[i:];return

def route(p):
    parts=list(p.parts)
    if parts and parts[0] in LANGS: parts.pop(0)
    return parts

def choose(raw,rel):
    parts=route(rel);first=parts[0] if parts else ''
    if first in EXCLUDED:return None,'excluded'
    page=Page(raw)
    if page.noindex:return None,'noindex'
    mains=[n for n in page.nodes if n['tag']=='main' and n['end']]
    if len(mains)!=1:return None,'missing-main'
    main=mains[0]; ns=[n for n in page.nodes if n['main'] and n['end']]
    # Homepage and job listing grids: safely anchor between complete blocks, never inside cards or controls.
    want = 'news' if parts==['index.html'] else 'paid-opportunities' if first=='casting-opportunities' else 'jobs' if first=='voice-acting-jobs' and parts[-1]=='index.html' else None
    if want:
        match=[n for n in ns if n['id']==want and n['tag']=='section']
        if len(match)==1:return match[0]['end'],'section-boundary'
    # A substantive editorial content container, also used by older guide/resource layouts.
    candidates=[n for n in ns if 'content' in n['class'] and n['tag'] in ('div','section','article')]
    if len(candidates)==1:
        c=candidates[0];ps=[n for n in ns if n['tag']=='p' and n['parent'] is c and n['text']>=20 and not n['class'].intersection({'lead','meta','newsroom-credit','affiliate-disclosure','fineprint','source','sources'})]
        if len(ps)>=2:return ps[1]['end'],'paragraph-2'
    # Structural candidate only. Future activation requires visual approval of these layouts.
    blocks=[n for n in ns if n['tag'] in ('section','article','div') and n['parent'] is main and not n['class'].intersection({'hero','calendar-mast','voice-hero','footer','layout'})]
    if len(blocks)>=2:return blocks[0]['end'],'section-boundary'
    return main['close'],'review-required'

def transform(raw,rel):
    clean=MARKER_RE.sub('',raw);offset,kind=choose(clean,rel)
    if offset is None:return clean,kind
    marker=f'<!-- actinguk-ad-slot: {kind}; state=disabled -->';updated=clean[:offset]+marker+clean[offset:]
    assert MARKER_RE.sub('',updated)==clean and len(MARKER_RE.findall(updated))==1
    return updated,kind

def run(site,check=False,dry=False):
    counts=Counter();samples={};changed=0
    for p in sorted(site.rglob('*.html')):
        raw=p.read_bytes().decode('utf-8');rel=p.relative_to(site);out,kind=transform(raw,rel);counts[kind]+=1;samples.setdefault(kind,str(rel))
        if out!=raw:
            changed+=1
            if check:raise SystemExit(f'Slot marker mismatch: {rel}')
            if not dry:p.write_bytes(out.encode('utf-8'))
    print(json.dumps({'counts':dict(counts),'changed':changed,'examples':samples},ensure_ascii=False))
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('--site',type=Path,required=True);cli.add_argument('--check',action='store_true');cli.add_argument('--dry-run',action='store_true');a=cli.parse_args();run(a.site,a.check,a.dry_run)
