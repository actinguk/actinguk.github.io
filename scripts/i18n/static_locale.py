"""Hash-locked, non-executing HTML text adapter for reviewed locale packs."""
from hashlib import sha256
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
import argparse, json, re

VOID = set("area base br col embed hr img input link meta param source track wbr".split())
BLOCKED = set("script style template svg math code pre kbd samp".split())
ATTRS = set("alt title aria-label aria-description placeholder".split())
DESCRIPTIVE_META = set("description og:title og:description og:image:alt twitter:title twitter:description twitter:image:alt".split())
ATTR = re.compile(r'''(?<![-\w:])(?P<name>[-\w:]+)\s*=\s*(?P<quote>["'])(?P<value>.*?)(?P=quote)''',re.S)
LANG = re.compile(r"[a-z]{2,3}(?:-[a-zA-Z0-9]{2,8})*\Z")

class Scanner(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source=source
        self.lines=[0]+[m.end() for m in re.finditer("\n",source)]
        self.stack=[]
        self.slots=[]
        self.lang=None
        self.risks=set()
        self.feed(source)
        self.close()

    def source_offset(self):
        row,col=self.getpos()
        return self.lines[row-1]+col

    def record(self,a,b,kind):
        if b<=a:return
        if self.slots and self.slots[-1][1]==a and self.slots[-1][2]==kind=="text":
            self.slots[-1]=(self.slots[-1][0],b,kind)
        else:
            self.slots.append((a,b,kind))

    def start(self,tag,attrs,closed=False):
        attrs=dict(attrs)
        raw=self.get_starttag_text()
        pos=self.source_offset()
        is_blocked=tag in BLOCKED or any(t in BLOCKED for t in self.stack)
        if tag in {"script","template"}:
            self.risks.add("dynamic-text-or-structured-data")
        if not is_blocked:
            for m in ATTR.finditer(raw):
                k=m["name"].lower()
                a,b=m.span("value")
                if tag=="html" and k=="lang":
                    if self.lang is not None:raise ValueError("Duplicate html language declaration")
                    self.lang=(pos+a,pos+b)
                elif (k in ATTRS or (tag=="meta" and k=="content" and (attrs.get("name") or attrs.get("property") or "").lower() in DESCRIPTIVE_META)
                      or (tag=="input" and k=="value" and (attrs.get("type") or "").lower() in {"submit","reset","button"})):
                    self.record(pos+a,pos+b,"attr:"+k)
            if not closed and tag not in VOID:self.stack.append(tag)
        elif not closed and tag not in VOID:self.stack.append(tag)

    def handle_starttag(self,tag,attrs): self.start(tag,attrs)
    def handle_startendtag(self,tag,attrs): self.start(tag,attrs,True)
    def handle_endtag(self,tag):
        if tag in self.stack:
            i=len(self.stack)-1-self.stack[::-1].index(tag)
            del self.stack[i:]
    def handle_data(self,data):
        if self.stack and not any(t in BLOCKED for t in self.stack):
            self.record(self.source_offset(),self.source_offset()+len(data),"text")
    def entity(self,name,starter):
        pos=self.source_offset()
        m=re.match(starter+re.escape(name)+r";?",self.source[pos:])
        if m:self.handle_data(m[0])
    def handle_entityref(self,name): self.entity(name,"&")
    def handle_charref(self,name): self.entity(name,"&#")

def scan(source):
    doc=Scanner(source)
    segments=[]
    for a,b,kind in doc.slots:
        raw=source[a:b]
        # Trim only literal source whitespace so formatting remains byte-equivalent.
        left=len(raw)-len(raw.lstrip())
        right=len(raw.rstrip())
        value=unescape(raw[left:right])
        if not value.strip():continue
        segments.append((a+left,a+right,kind,value))
    return doc,segments

def extract(source):
    doc,segments=scan(source)
    return {"schema":1,"source_sha256":sha256(source.encode("utf-8")).hexdigest(),
      "segments":{str(i):{"kind":kind,"source":value} for i,(_,_,kind,value) in enumerate(segments)},
      "warnings":sorted(doc.risks)}

def render(source,pack,locale):
    if not isinstance(locale,str) or not LANG.fullmatch(locale):raise ValueError("Invalid locale")
    if pack.get("schema")!=1 or pack.get("source_sha256")!=sha256(source.encode("utf-8")).hexdigest():
        raise ValueError("Translation source revision changed")
    doc,segments=scan(source)
    translations=pack.get("translations")
    if not isinstance(translations,dict) or set(translations)!=set(map(str,range(len(segments)))):
        raise ValueError("Translation segment set is incomplete or mismatched")
    if not doc.lang:raise ValueError("Missing quoted html lang attribute")
    edits=[(*doc.lang,escape(locale,quote=True))]
    for i,(a,b,kind,original) in enumerate(segments):
        value=translations[str(i)]
        if not isinstance(value,str) or not value.strip() or len(value)>max(4000,6*len(original)) or any(ord(c)<32 and c not in "\t\n\r" for c in value):
            raise ValueError(f"Invalid translation segment {i}")
        if kind.startswith("attr:") and any(c in "\r\n\t" for c in value):raise ValueError(f"Invalid multiline attribute {i}")
        edits.append((a,b,escape(value.strip(),quote=kind!="text")))
    for a,b,value in sorted(edits,reverse=True):
        source=source[:a]+value+source[b:]
    return source

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=["extract","render"])
    p.add_argument("source",type=Path)
    p.add_argument("--pack",type=Path)
    p.add_argument("--locale")
    a=p.parse_args()
    source=a.source.read_bytes().decode("utf-8")
    if a.mode=="extract":
        print(json.dumps(extract(source),ensure_ascii=False,indent=2))
    elif not(a.pack and a.locale):p.error("render requires --pack and --locale")
    else: print(render(source,json.loads(a.pack.read_text(encoding="utf-8")),a.locale),end="")

if __name__=="__main__":cli()
