"""Regression: default fringe calendar contains only verified 7-day runs, in every locale."""
import importlib.util
import json
import os
from pathlib import Path
from html.parser import HTMLParser
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DAY = '2026-12-30'
BASE = '/london-fringe-theatre/'

class Calendar(HTMLParser):
    def __init__(self, source):
        super().__init__(); self.stack=[]; self.cards={}; self.links=set(); self.feed(source)
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=='section': self.stack.append(a.get('id'))
        if tag=='a':
            href=a.get('href','')
            if href.startswith('#'): self.links.add(href[1:])
            if href.startswith(BASE) and href.endswith('.html') and self.stack:
                key=next((x for x in reversed(self.stack) if x),None)
                if key: self.cards.setdefault(key,set()).add(href)
    def handle_endtag(self,tag):
        if tag=='section' and self.stack:self.stack.pop()

def rec(name,start,end):
    x={'url':BASE+name+'.html','title':name,'description':'Fixture production','date':'2026-12-29',
       'category':'Theatre preview','source':'https://example.org/'+name,'venue':'Fixture theatre','endDate':end}
    if start:x['startDate']=start
    return x

rows=[rec('running','2026-12-20','2027-01-03'),rec('opening','2027-01-05','2027-01-10'),
      rec('future','2027-01-06','2027-01-20'),rec('spring','2027-03-01','2027-03-20'),
      rec('unknown',None,'2027-01-02'),rec('expired','2026-12-01','2026-12-29'),
      rec('invalid','2027-01-10','2027-01-01')]
expected={'this-week':{'running','opening'},'opening-soon':{'opening'},'last-chance':{'running'},
          'opening-later':{'future','spring'},'other-current-coverage':{'unknown'}}
expected={k:{BASE+n+'.html' for n in v}for k,v in expected.items()}

def check(source):
    page=Calendar(source)
    assert page.cards==expected,(page.cards,expected)
    assert set(expected)<=page.links, page.links

with tempfile.TemporaryDirectory()as td:
    p=Path(td);(p/'news').mkdir();(p/'news/editorial-index.json').write_text(json.dumps({'articles':rows}));(p/'rss.xml').write_text('<rss/>')
    env=dict(os.environ,ACTINGUK_DAY=DAY)
    subprocess.run(['node',str(ROOT/'scripts/generate-discovery.mjs')],cwd=p,env=env,check=True)
    check((p/'london-fringe-theatre/calendar/index.html').read_text())
    model=json.loads(subprocess.check_output(['node',str(ROOT/'scripts/i18n/fringe-schedule-data.mjs'),str(p/'news/editorial-index.json')],env=env,text=True))
    assert model['end']=='2027-01-05'
    spec=importlib.util.spec_from_file_location('fringe_calendar_locale',ROOT/'scripts/i18n/fringe_calendar_locale.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    ready={r['url']:'<html><head><meta name="description" content="Fixture production"></head><body><h1>'+r['title']+'</h1></body></html>'for r in rows}
    packs=sorted((ROOT/'scripts/i18n/fringe-calendar-reviewed').glob('fringe-calendar.*.json'))
    assert len(packs)==8
    for pack in packs:
        data=json.loads(pack.read_text());check(module.render(model,data,data['locale'],data['locale'],ready))
css=(ROOT/'assets/fringe-calendar.css').read_text()
assert 'main:has(#opening-later:target)' in css and 'main:has(#other-current-coverage:target)' in css
print('PASS: English and all eight localized calendar tabs; 7-day year rollover, future, unknown, expired and invalid all partitioned correctly.')
