"""Build immutable, exact English strings for the existing Acting UK homepage."""
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import argparse, json, re

START, END = '<!-- call-sheet:edition:start -->', '<!-- call-sheet:edition:end -->'
KEEP_ATTRS = {'aria-label','title','placeholder','alt'}
META = {'description','og:title','og:description','og:image:alt'}

def key(s):
    return sha256(s.encode()).hexdigest()

def strings_data(source, name):
    # Parse literal JSON only. No JS execution, no production script rewriting.
    block=re.search(r'(?m)^const '+re.escape(name)+r'\s*=\s*([\[{])',source)
    if not block: raise ValueError('Missing constant: '+name)
    text=source[block.start(1):]
    data,end=json.JSONDecoder().raw_decode(text)
    if not text[end:].lstrip().startswith(';'): raise ValueError('Nonliteral JS constant: '+name)
    return data

class Static(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden=[]; self.items={}
    def add(self,text,where):
        t=text.strip()
        if not t or not any(c.isalpha() for c in t):return
        self.items.setdefault(t,set()).add(where)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ('script','style'): self.hidden.append(tag)
        if self.hidden:return
        for k,v in attrs:
            if v and (k in KEEP_ATTRS or (tag=='meta' and k=='content' and (a.get('name') or a.get('property')) in META)):
                self.add(v,tag+'@'+k)
    def handle_endtag(self,tag):
        if self.hidden and tag==self.hidden[-1]: self.hidden.pop()
    def handle_data(self,value):
        if not self.hidden: self.add(value,'text')

def report(html, js):
    if html.count(START)!=1 or html.count(END)!=1 or html.index(START)>=html.index(END): raise ValueError('Invalid editable homepage edition boundary')
    begin,_,rest=html.partition(START)
    daily,_,end=rest.partition(END)
    shell=begin+START+'\n'+END+end
    p=Static();p.feed(shell);p.close()
    rows=strings_data(js,'data')
    guides=strings_data(js,'guides')
    paths=strings_data(js,'resourcePaths')
    guidepaths=strings_data(js,'guidePaths')
    categories=strings_data(js,'categories')
    if len(guides)!=len(guidepaths):raise ValueError('Guide data and routes do not match')
    if any(len(row)!=6 for row in rows) or any(row[0]+'|'+row[1] not in paths for row in rows):raise ValueError('Directory rows and routes do not match')
    ui=['Read our guide','No matching resources. Try another search or clear the filters.','Further reading: consult the source named in the full guide.']
    semantic={
        'directory.summary':{paths[r[0]+'|'+r[1]]:key(r[5]) for r in rows},
        'guide.items':{path:{'category':key(r[1]),'title':key(r[2]),'description':key(r[3]),'steps':list(map(key,r[4]))} for path,r in zip(guidepaths,guides)},
        'runtime.groups':{k:list(items) for k,items in {'category':categories,'region':sorted({r[2] for r in rows}),'resource_type':sorted({r[3] for r in rows}),'ui':ui}.items()},
    }
    for r in rows:
        for i,label in ((0,'category'),(2,'region'),(3,'resource_type'),(5,'directory.summary')):
            p.add(r[i],label)
    for r in guides:
        for i,label in ((1,'guide.category'),(2,'guide.title'),(3,'guide.description')):p.add(r[i],label)
        for step in r[4]:p.add(step,'guide.step')
    for t in ui+categories:p.add(t,'runtime.ui')
    # A locale-specific formatter, not a text-token replacement; translators may reposition both variables.
    p.add('{total} resources · showing {showing}','runtime.result_count')
    shell_labels=['No edition has been published yet.','Latest edition','Also in this edition','More from this edition','Friday fringe picks','Three shows on our radar','See what’s on this week']
    for t in shell_labels:p.add(t,'daily.ui')
    dynamic=Static();dynamic.feed(daily);dynamic.close()
    return {'schema':1,'source':{'page':'index.html','shell_sha256':key(shell.rstrip('\n')),'js_sha256':key(js),'daily_sha256':key(daily)},
            'strings':{key(t):{'en':t,'contexts':sorted(c)} for t,c in sorted(p.items.items())},
            'bindings':semantic,
            'daily':{'translatable_shell_labels':{t:key(t) for t in shell_labels},'sample_nodes':len(dynamic.items),'rebuild_from':'news/editorial-index.json','join_key':'canonical article URL + revision hash + locale'}}

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('source',type=Path)
    x=a.parse_args()
    print(json.dumps(report((x.source/'index.html').read_text(),(x.source/'assets/index.js').read_text()),ensure_ascii=False,indent=2))
