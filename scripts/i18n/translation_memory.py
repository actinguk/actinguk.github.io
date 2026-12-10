"""Offline memory for reviewed, source-verifiable snippets and locale readiness."""
import argparse
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re

from static_locale import scan, render

LOCALES=("de","fr","es","ko","zh-cn","ja","it","uk")
HTML_LANG={"zh-cn":"zh-CN"}
SCHEMA=1
KEY=re.compile(r"[0-9a-f]{64}\Z")
SAFE_SCRIPTS={"/assets/analytics.js","/assets/article-audio.js"}
INLINE=re.compile(r"(?:\s|</?(?:a|abbr|b|cite|del|em|i|ins|mark|q|small|span|strong|sub|sup|time|u)\b[^>]*>)*\Z",re.I)

def json_key(value):
    return sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

class ScriptAudit(HTMLParser):
    def __init__(self,src):
        super().__init__()
        self.dynamic=set()
        self.feed(src)
        self.close()
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="template":
            self.dynamic.add("template")
        if tag!="script" or d.get("type")=="application/ld+json":
            return
        path=(d.get("src") or "").split("?",1)[0]
        if path not in SAFE_SCRIPTS:
            self.dynamic.add(path or "inline-script")

def units(source):
    _, segments=scan(source)
    results=[]
    for i,(a,b,kind,value) in enumerate(segments):
        ctx={"kind":kind,"source":value}
        if kind=="text":
            # Attribute slots inside inline markup are not visible neighbors.
            text_i=i-1
            while text_i>=0 and segments[text_i][2]!="text":
                text_i-=1
            if text_i>=0:
                prev=segments[text_i]
                if INLINE.fullmatch(source[prev[1]:a]) and "<" in source[prev[1]:a]:
                    ctx["leading"]=prev[3][-120:]
            text_i=i+1
            while text_i<len(segments) and segments[text_i][2]!="text":
                text_i+=1
            if text_i<len(segments):
                nxt=segments[text_i]
                if INLINE.fullmatch(source[b:nxt[0]]) and "<" in source[b:nxt[0]]:
                    ctx["trailing"]=nxt[3][:120]
        results.append((str(i),json_key(ctx),ctx))
    return results

def snapshot(root, route_allowlist=None):
    # Reuse the canonical public inventory; never walk arbitrary input outside it.
    from inventory import inventory
    root=Path(root).resolve()
    inv=inventory(root)
    if inv["duplicates"] or inv["excluded"] or not inv["entries"]:
        raise ValueError("Canonical inventory must pass before indexing")
    pages={}
    phrases={}
    for row in inv["entries"]:
        route=row["route"]
        if route_allowlist is not None and route not in route_allowlist:continue
        path=root/row["file"]
        source=path.read_bytes().decode("utf-8")
        pairs=units(source)
        for slot,key,ctx in pairs:
            if key not in phrases:
                phrases[key]={**ctx,"example_route":route,"occurrences":0}
            phrases[key]["occurrences"]+=1
        pages[route]={"source_sha256":sha256(source.encode()).hexdigest(),
                      "slots":{slot:key for slot,key,_ in pairs},
                      "dynamic_blockers":sorted(ScriptAudit(source).dynamic)}
    if route_allowlist is not None and set(pages)!=set(route_allowlist):
        raise ValueError("A selected route is absent from the canonical public inventory")
    return {"schema":SCHEMA,"pages":pages,"phrases":dict(sorted(phrases.items()))}

def read_memory(value):
    if value is None:return {}
    if not isinstance(value,dict) or value.get("schema")!=SCHEMA or not isinstance(value.get("locales"),dict):
        raise ValueError("Invalid translation memory schema")
    out={}
    for lang,rows in value["locales"].items():
        if lang not in LOCALES or not isinstance(rows,dict):raise ValueError("Unsupported translation memory locale")
        out[lang]={}
        for key,row in rows.items():
            if not KEY.fullmatch(key) or not isinstance(row,dict):
                raise ValueError("Invalid translation memory record")
            text=row.get("text")
            if row.get("status") not in {"draft","reviewed"} or not isinstance(text,str) or not text.strip() or len(text)>25000 or any(ord(c)<32 and c not in "\t\n\r" for c in text):
                raise ValueError("Invalid translation memory text")
            out[lang][key]=(row["status"],text)
    return out

def text_fits(ctx,text):
    return (isinstance(text,str) and 1<=len(text.strip())<=max(4000,6*len(ctx["source"]))
            and not (ctx["kind"].startswith("attr:") and any(c in "\r\n\t" for c in text)))

def readiness(index,memory,supported_dynamic=frozenset()):
    days={}
    for locale in LOCALES:
        counts=Counter(dict.fromkeys(("ready","needs_review","missing","dynamic_blocked"),0))
        pages=[]
        entries=memory.get(locale,{})
        for route, rec in sorted(index["pages"].items()):
            unique=set(rec["slots"].values())
            reviewed=sum(entries.get(k,(None,None))[0]=="reviewed" and text_fits(index["phrases"][k],entries[k][1]) for k in unique)
            draft=sum(entries.get(k,(None,None))[0]=="draft" and text_fits(index["phrases"][k],entries[k][1]) for k in unique)
            missing=len(unique)-reviewed-draft
            dyn=set(rec["dynamic_blockers"])-set(supported_dynamic)
            if missing:status="missing"
            elif draft:status="needs_review"
            elif dyn:status="dynamic_blocked"
            else:status="ready"
            counts[status]+=1
            pages.append({"route":route,"status":status,"reviewed":reviewed,"draft":draft,
                          "missing":missing,"unsupported_dynamic":sorted(dyn)})
        days[locale]={"counts":dict(counts),"pages":pages}
    return {"schema":SCHEMA,"source_pages":len(index["pages"]),"unique_phrases":len(index["phrases"]),"locales":days}

def materialize(source,locale,memory,supported_dynamic=frozenset()):
    if locale not in LOCALES:raise ValueError("Unsupported edition")
    unresolved=ScriptAudit(source).dynamic-set(supported_dynamic)
    if unresolved:raise ValueError("Unsupported dynamic page content: "+", ".join(sorted(unresolved)))
    selected={}
    entries=memory.get(locale,{})
    for slot,key,ctx in units(source):
        status,text=entries.get(key,(None,None))
        if status!="reviewed":raise ValueError("Unreviewed or missing segment "+slot)
        selected[slot]=text
    pack={"schema":SCHEMA,"source_sha256":sha256(source.encode()).hexdigest(),"translations":selected}
    # Render once as validation of adapter-specific escaping/attribute constraints.
    render(source,pack,HTML_LANG.get(locale,locale))
    return pack

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=["index","status"])
    p.add_argument("site",type=Path)
    p.add_argument("--memory",type=Path)
    p.add_argument("--route",action="append")
    a=p.parse_args()
    index=snapshot(a.site,set(a.route) if a.route else None)
    mem=read_memory(json.loads(a.memory.read_text(encoding="utf-8")) if a.memory else None)
    print(json.dumps(index if a.mode=="index" else readiness(index,mem),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
