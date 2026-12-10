"""Extract and render translation bundles for the existing Acting UK Jobs template.

All destination URLs and card groups remain source HTML. A release is fail-closed:
exact source revision and complete reviewed text required. This module never deploys.
"""
import argparse
from collections import Counter
from hashlib import sha256
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
import json, re

ROUTE = "/casting-opportunities/"
LOCALES = {"de","fr","es","ko","zh-cn","ja","it","uk"}
SKIP = {"script","style","svg","code","template","noscript"}
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
DIGITS = re.compile(r"(?<!\w)[0-9]+(?:[.,][0-9]+)*(?![0-9])")
MONEY = re.compile(r"£\s*[0-9]+(?:[.,][0-9]+)*")
META_ATTR = re.compile(r"""\bcontent\s*=\s*(["'])(.*?)\1""",re.S)

class Slots(HTMLParser):
    def __init__(self, s):
        super().__init__(convert_charrefs=False)
        self.source = s
        self.lines = [0]+[m.end() for m in re.finditer("\n",s)]
        self.stack = []
        self.spans = []
        self.buffer = None
        self.feed(s)
        self.flush()
        self.close()

    def pos(self):
        line, col = self.getpos()
        return self.lines[line-1]+col

    def scope(self):
        for tag, attr in reversed(self.stack):
            if tag=="article":
                return attr.get("id") or "casting"
            if tag=="section" and attr.get("id"):return attr["id"]
        return "page"

    def flush(self):
        if self.buffer is None:return
        start,end,scope=self.buffer
        token=self.source[start:end]
        self.buffer=None
        core=token.strip()
        value=unescape(core)
        if not core or not any(ch.isalpha() for ch in value):return
        offset=len(token)-len(token.lstrip())
        self.spans.append((start+offset,start+offset+len(core),value,scope))

    def chars(self,n):
        if any(t in SKIP for t,a in self.stack):return
        if not any(t in {"head","body"} for t,a in self.stack):return
        offset=self.pos()
        if self.buffer and self.buffer[1]==offset:
            self.buffer=(self.buffer[0],offset+n,self.buffer[2])
        else:
            self.flush()
            self.buffer=(offset,offset+n,self.scope())

    def handle_data(self,d):self.chars(len(d))
    def handle_entityref(self,n):self.chars(len(n)+2)
    def handle_charref(self,n):self.chars(len(n)+3)
    def handle_comment(self,data):self.flush()

    def handle_starttag(self,tag,attrs):
        self.flush()
        attrs=dict(attrs)
        if tag=="meta" and (attrs.get("name")=="description" or attrs.get("property") in {"og:title","og:description"}):
            m=META_ATTR.search(self.get_starttag_text())
            if m:
                self.spans.append((self.pos()+m.start(2),self.pos()+m.end(2),unescape(m[2]),"metadata"))
        if tag not in VOID:self.stack.append((tag,attrs))
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in VOID:self.handle_endtag(tag)
    def handle_endtag(self,tag):
        self.flush()
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                self.stack=self.stack[:i]
                break

def key(text):
    """Stable across article reordering; English wording change yields a new key."""
    return sha256(text.encode()).hexdigest()[:20]

def extract(source):
    if not re.search(r'<link\b[^>]*href="https://actinguk\.com/casting-opportunities/"[^>]*>',source):
        raise ValueError("not the canonical English Jobs page")
    spans=Slots(source).spans
    rows={}
    for _,_,text,scope in spans:
        k=key(text)
        if k not in rows:rows[k]={"english":text,"scope":[]}
        if rows[k]["english"]!=text:raise ValueError("text hash collision")
        if scope not in rows[k]["scope"]:rows[k]["scope"].append(scope)
    return {"route":ROUTE,"source_sha256":sha256(source.encode()).hexdigest(),"fields":rows}

def numeric(text):
    # Preserve factual numerals, even where the date's grammar/order changes.
    return Counter(v.replace(",","").replace(".","") for v in DIGITS.findall(text))

MONTHS = ("January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December")
MONTH_DAY_EN = re.compile(r"\b([0-9]{1,2})(?:st|nd|rd|th)\s+(" + "|".join(MONTHS) + r")\b")
MONTH_DAY_EAST = re.compile(r"(?<![0-9])([0-9]{1,2})\s*[월月]\s*([0-9]{1,2})\s*[일日]")
MONTH_EAST = re.compile(r"(?<![0-9])([0-9]{1,2})\s*[월月]")

def matching_numbers_and_dates(english, target, locale):
    if locale not in {"ja", "ko", "zh-cn"}:
        return numeric(english) == numeric(target)
    # East Asian dates normally number the month. Validate month/day pairs
    # instead of rejecting the extra digits or discarding them unchecked.
    en_dates = Counter((MONTHS.index(month)+1, int(day))
                       for day, month in MONTH_DAY_EN.findall(english))
    local_dates = Counter((int(month), int(day))
                          for month, day in MONTH_DAY_EAST.findall(target))
    if en_dates != local_dates:
        return False
    masked = MONTH_EAST.sub(" ", target)
    # Never discard a numbered month that wasn't part of a validated pair.
    if len(MONTH_EAST.findall(target)) != sum(local_dates.values()):
        return False
    return numeric(english) == numeric(masked)

def amounts(text):
    return Counter(re.sub(r"\s+","",v) for v in MONEY.findall(text))

def render(source, pack):
    current=extract(source)
    if pack.get("route")!=ROUTE or pack.get("source_sha256")!=current["source_sha256"]:
        raise ValueError("Jobs source changed; review new or changed slots before release")
    locale=pack.get("locale")
    if locale not in LOCALES or pack.get("reviewed") is not True or pack.get("schema")!=1:
        raise ValueError("need a reviewed translation for one supported locale")
    targets=pack.get("translations")
    if not isinstance(targets,dict) or set(targets)!=set(current["fields"]):
        raise ValueError("every current source text slot must be translated")
    for k,v in targets.items():
        en=current["fields"][k]["english"]
        if not isinstance(v,str) or not v.strip() or v.strip()!=v or len(v)>4000 or any(ord(c)<32 for c in v):
            raise ValueError("invalid translated text: "+k)
        if not matching_numbers_and_dates(en,v,locale) or amounts(en)!=amounts(v):raise ValueError("dates, numerals or pounds changed: "+k)
    out=source
    for start,end,old,_scope in reversed(Slots(source).spans):
        out=out[:start]+escape(targets[key(old)],quote=True)+out[end:]
    lang="zh-CN" if locale=="zh-cn" else locale
    out=re.sub(r'(<html\s+lang=")en-GB(")',lambda m:m[1]+lang+m[2],out,count=1)
    out=out.replace('href="https://actinguk.com'+ROUTE+'"','href="https://actinguk.com/'+locale+ROUTE+'"',1)
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--pack",type=Path)
    a=p.parse_args()
    s=a.source.read_text(encoding="utf8")
    if a.pack:print(render(s,json.loads(a.pack.read_text(encoding="utf8"))),end="")
    else: print(json.dumps(extract(s),ensure_ascii=False,indent=2))
