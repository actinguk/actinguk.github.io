#!/usr/bin/env python3
"""Complete and format page-specific SEO heads on the final public artifact.

Never changes a body, URL, reviewed editorial source, script payload, or held
page. The renderer runs after all locale, opportunity, ad and image overlays.
"""
from __future__ import annotations
from collections import Counter
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import argparse
import json
import re
import xml.etree.ElementTree as ET

BASE = "https://actinguk.com"
LOCALES = {"en-gb":"en_GB","de":"de_DE","es":"es_ES","fr":"fr_FR",
           "it":"it_IT","ja":"ja_JP","ko":"ko_KR","uk":"uk_UA","zh-cn":"zh_CN"}
LANG_FOLDERS = set(LOCALES) - {"en-gb"}
BRAND_IMAGE = BASE + "/favicon-512.png"
BRAND_ALT = {"en-gb":"Acting UK logo","de":"Logo von Acting UK","es":"Logotipo de Acting UK",
             "fr":"Logo d’Acting UK","it":"Logo di Acting UK","ja":"Acting UKのロゴ",
             "ko":"Acting UK 로고","uk":"Логотип Acting UK","zh-cn":"Acting UK 标志"}
ARTICLE_TYPES = {"Article", "NewsArticle", "BlogPosting", "TechArticle", "Report",
                 "AnalysisNewsArticle", "ReviewNewsArticle", "OpinionNewsArticle"}
PAGE_TYPES = ARTICLE_TYPES | {"WebPage", "CollectionPage", "ContactPage", "AboutPage",
                              "ProfilePage", "FAQPage", "WebSite", "ItemPage"}
HEAD = re.compile(r'(<head\b[^>]*>)(.*?)(</head\s*>)', re.I | re.S)
ATTRS = r'''(?:[^>"']|"[^"]*"|'[^']*')*'''
HEAD_TOKEN = re.compile(
    r'<!--.*?-->|<(?P<block>script|style|title|noscript)\b'+ATTRS+
    r'>.*?</(?P=block)\s*>|<(?:meta|link|base)\b'+ATTRS+r'>', re.I|re.S)
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
SITEMAP_NAME = "languages-sitemap.xml"

def esc(x): return escape(str(x),quote=True)
def meta(key,value):
    attr = "property" if key.startswith("og:") else "name"
    return f'<meta {attr}="{esc(key)}" content="{esc(value)}">'

def canonical_for(rel):
    return BASE + "/" + (rel[:-10] if rel.endswith("index.html") else rel)

class HeadParser(HTMLParser):
    def __init__(self, raw):
        super().__init__(convert_charrefs=True)
        self.lang=""; self.title=""; self.metas={}; self.links=[]; self.schemas=[]
        self.title_open=False; self.schema_open=False; self.buf=""; self.charset=0
        self.feed(raw)
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=="html": self.lang=a.get("lang","")
        elif tag=="title": self.title_open=True
        elif tag=="meta":
            if "charset" in a: self.charset+=1
            key=a.get("property") or a.get("name") or a.get("http-equiv")
            if key: self.metas.setdefault(key.lower(),[]).append(a.get("content",""))
        elif tag=="link": self.links.append(a)
        elif tag=="script" and a.get("type")=="application/ld+json":
            self.schema_open=True; self.buf=""
    def handle_data(self, data):
        if self.title_open: self.title+=data
        if self.schema_open: self.buf+=data
    def handle_endtag(self, tag):
        if tag=="title": self.title_open=False
        elif tag=="script" and self.schema_open:
            self.schemas.append(json.loads(self.buf)); self.schema_open=False
    def get(self,key):
        vals=self.metas.get(key,[])
        if len(vals)>1: raise ValueError(f"Duplicate {key}")
        return vals[0] if vals else ""
    def canonical(self):
        links=[a.get("href","") for a in self.links if a.get("rel")=="canonical"]
        if len(links)!=1: raise ValueError("Missing or duplicate canonical")
        return links[0]
    def held(self):
        return bool(self.get("refresh") or any("noindex" in self.get(key).lower()
                   for key in ("robots","googlebot","bingbot")))

def nodes(data):
    if isinstance(data,list):
        for x in data: yield from nodes(x)
    elif isinstance(data,dict):
        if "@graph" in data: yield from nodes(data["@graph"])
        else: yield data

def types(node):
    value=node.get("@type",[])
    return set(value if isinstance(value,list) else [value])

def article_from(parsed):
    for data in parsed.schemas:
        for node in nodes(data):
            if types(node) & ARTICLE_TYPES: return node
    return None

def english_rel(rel):
    parts=rel.split("/")
    return "/".join(parts[1:]) if parts[0] in LANG_FOLDERS else rel

def publisher():
    return {"@type":"Organization","@id":BASE+"/#organization","name":"Acting UK","url":BASE+"/"}

def schema_for(rel, h, image, english):
    url=h.canonical(); lang=h.lang; stem=english_rel(rel)
    title=h.get("og:title") or h.title
    if title.endswith(" | Acting UK"): title=title[:-12]
    desc=h.get("description")
    website={"@id":BASE+"/#website"}
    common={"@id":url+"#page","url":url,"name":title,"description":desc,
            "inLanguage":lang,"isPartOf":website,"publisher":publisher()}
    source=article_from(english.get(stem,h))
    if h.get("og:type")=="article" and source is not None:
        html_type=source.get("@type")
        result={"@context":"https://schema.org","@type":html_type,"@id":url+"#article",
                "headline":title,"description":desc,"url":url,"inLanguage":lang,
                "mainEntityOfPage":{"@type":"WebPage","@id":url},
                "isPartOf":website,"publisher":publisher()}
        for field in ("datePublished","dateModified","author"):
            if field in source: result[field]=source[field]
        if image != BRAND_IMAGE: result["image"]=[image]
        return result
    collection=(stem.endswith("/index.html") and stem.split("/")[0] in {
        "casting-opportunities","regional-casting","voice-acting-jobs","news",
        "london-fringe-theatre","guides","agents","training","casting","coaches",
        "resources","journal"}) or stem in {"directory.html","coaches.html","journal.html"}
    kind="CollectionPage" if collection else ("AboutPage" if stem=="about/index.html" else
         "ContactPage" if stem=="contact/index.html" else "WebPage")
    page={"@type":kind,**common}
    if stem=="index.html":
        return {"@context":"https://schema.org","@graph":[publisher(),
                {"@type":"WebSite","@id":BASE+"/#website","name":"Acting UK",
                 "url":BASE+"/","publisher":{"@id":BASE+"/#organization"}},page]}
    return {"@context":"https://schema.org",**page}

def head_tokens(content):
    matches=list(HEAD_TOKEN.finditer(content))
    end=0
    for m in matches:
        if content[end:m.start()].strip():
            raise ValueError("Unrecognised head markup")
        end=m.end()
    if content[end:].strip():
        raise ValueError("Unrecognised trailing head markup")
    return [m.group(0).strip() for m in matches]

def format_head(tokens):
    # Keep security directives before anything executable. Arrange metadata
    # consistently, but retain the exact order and payload of all resource tags.
    groups=[[],[],[],[],[],[],[],[],[]]
    for tag in tokens:
        if re.match(r'<meta\s+charset\b',tag,re.I): group=0
        elif re.match(r'<meta\b',tag,re.I):
            if re.search(r'http-equiv=|name=["\']referrer',tag,re.I): group=1
            elif re.search(r'name=["\']viewport',tag,re.I): group=2
            elif re.search(r'property=["\']og:',tag,re.I): group=5
            elif re.search(r'name=["\']twitter:',tag,re.I): group=6
            else: group=4
        elif re.match(r'<title\b',tag,re.I): group=3
        elif re.match(r'<link\b',tag,re.I) and re.search(r'rel=["\']canonical|hreflang=',tag,re.I): group=4
        elif re.match(r'<script\b[^>]*type=["\']application/ld\+json["\']',tag,re.I):
            group=7
            data=json.loads(tag[tag.index(">")+1:tag.lower().rindex("</script")])
            lines=json.dumps(data,ensure_ascii=False,indent=2).replace("<","\\u003c").splitlines()
            tag=tag[:tag.index('>')+1]+'\n'+"\n".join("    "+line for line in lines)+'\n  </script>'
        else: group=8
        groups[group].append(tag)
    # Canonical and alternate links are kept in their existing order, but before
    # Open Graph and social metadata so the head is easy to inspect.
    og_order=["og:type","og:site_name","og:title","og:description","og:url","og:locale","og:image","og:image:alt"]
    tw_order=["twitter:card","twitter:title","twitter:description","twitter:image","twitter:image:alt"]
    def rank(tag,order):
        return next((i for i,k in enumerate(order) if f'"{k}"' in tag),len(order))
    groups[5].sort(key=lambda t:rank(t,og_order))
    groups[6].sort(key=lambda t:rank(t,tw_order))
    return "\n"+"\n".join("  "+tag for group in groups for tag in group)+"\n"

def complete(rel, raw, h, english):
    if h.held(): return raw
    url=canonical_for(rel)
    if h.canonical()!=url: raise ValueError("Incorrect canonical")
    if not h.title.strip() or not h.get("description").strip() or not h.get("viewport") or h.charset!=1:
        raise ValueError("Missing critical page-specific head metadata")
    lang=h.lang.lower()
    if lang not in LOCALES: raise ValueError("Unrecognised page language")
    if h.get("og:url") not in ("",url): raise ValueError("Wrong Open Graph URL")
    if "noindex" in h.get("robots").lower(): raise ValueError("Unexpected noindex")
    image=h.get("og:image") or BRAND_IMAGE
    alt=h.get("og:image:alt") or (BRAND_ALT[lang] if image==BRAND_IMAGE else "")
    if not alt:
        raise ValueError("A real editorial image is missing its reviewed alt text")
    match=HEAD.search(raw)
    if not match: raise ValueError("Missing head")
    tags=head_tokens(match.group(2))
    # Metadata values are specific to this edition; never copy the homepage title.
    desired={"robots":"index,follow,max-image-preview:large,max-snippet:-1",
             "theme-color":"#E6EFF0","og:type":"website","og:site_name":"Acting UK",
             "og:title":h.title,"og:description":h.get("description"),"og:url":url,
             "og:locale":LOCALES[lang],"og:image":image,"og:image:alt":alt,
             "twitter:card":"summary_large_image" if image!=BRAND_IMAGE else "summary",
             "twitter:title":h.get("og:title") or h.title,
             "twitter:description":h.get("og:description") or h.get("description"),
             "twitter:image":image,"twitter:image:alt":alt}
    for key,value in desired.items():
        existing=h.get(key)
        if key=="robots" and existing:
            directives=[d.strip() for d in existing.split(",") if d.strip()]
            # Never override restrictions. Apply the standard preview policy only
            # where an existing restrictive equivalent has not been declared.
            if not any(d.lower().startswith("max-image-preview:") or d.lower()=="noimageindex" for d in directives):
                directives.append("max-image-preview:large")
            if not any(d.lower().startswith("max-snippet:") or d.lower()=="nosnippet" for d in directives):
                directives.append("max-snippet:-1")
            value=",".join(directives)
        replace=(key=="og:locale" or key=="robots" or key=="theme-color" and existing.lower()=="#f5f2eb")
        if replace and existing and existing!=value:
            attr="property" if key.startswith("og:") else "name"
            pattern=r'\b'+attr+r'=["\']'+re.escape(key)+r'["\']'
            tags=[meta(key,value) if re.search(pattern,t,re.I) else t for t in tags]
        elif not existing:
            tags.append(meta(key,value))
    allnodes=[n for schema in h.schemas for n in nodes(schema)]
    if any("JobPosting" in types(n) for n in allnodes) and (english_rel(rel)=="casting-opportunities/index.html" or english_rel(rel).startswith("regional-casting/")):
        raise ValueError("Job board must not expose individual JobPosting markup")
    if not any(types(n) & PAGE_TYPES for n in allnodes):
        schema=schema_for(rel,h,image,english)
        tags.append('<script type="application/ld+json">\n'+
                    json.dumps(schema,ensure_ascii=False,indent=2).replace("<","\\u003c")+
                    '\n  </script>')
    # Move UTF-8 declaration to first tag without changing the CSP policy itself.
    charset=[t for t in tags if re.match(r'<meta\s+charset\b',t,re.I)]
    if len(charset)==1: tags=charset+[t for t in tags if t!=charset[0]]
    prefix=raw[:match.start()]
    if prefix and not prefix.endswith("\n"): prefix+="\n"
    result=prefix+match.group(1)+format_head(tags)+raw[match.end(2):]
    # Nothing after </head>, including CSS, ads, navigation, and audio, changes.
    assert result.split("</head>",1)[1]==raw.split("</head>",1)[1]
    return result

def apply(site,check=False):
    site=Path(site);parsed={}; paths={}
    for p in sorted(site.rglob("*.html")):
        rel=p.relative_to(site).as_posix()
        if rel.split("/")[0] in {"scripts","content","templates","docs","desk","analytics",".github"}: continue
        raw=p.read_text(encoding="utf-8")
        match=HEAD.search(raw)
        if not match: raise ValueError(rel+": no head")
        try: parsed[rel]=HeadParser(raw[:match.end()])
        except Exception as e: raise ValueError(rel+": "+str(e)) from e
        paths[rel]=p
    pending=[];counts=Counter();locales=[];indexable={}
    for rel,h in parsed.items():
        if h.held(): counts["held"]+=1; continue
        try: updated=complete(rel,paths[rel].read_text(encoding="utf-8"),h,parsed)
        except Exception as e: raise ValueError(rel+": "+str(e)) from e
        verified=HeadParser(updated[:HEAD.search(updated).end()])
        for key in ("description","robots","viewport","theme-color","og:type","og:site_name",
                    "og:title","og:description","og:url","og:locale","og:image","og:image:alt",
                    "twitter:card","twitter:title","twitter:description","twitter:image","twitter:image:alt"):
            if not verified.get(key): raise ValueError(f"{rel}: missing {key}")
        for data in verified.schemas:
            for n in nodes(data):
                if types(n) & (PAGE_TYPES - {"WebSite"}):
                    if n.get("url")!=verified.canonical() or str(n.get("inLanguage","")).lower()!=verified.lang.lower():
                        raise ValueError(f"{rel}: page schema URL or language mismatch")
        indexable[verified.canonical()]=verified
        counts["indexable"]+=1
        if rel.split("/")[0] in LANG_FOLDERS: locales.append(h.canonical())
        if updated!=paths[rel].read_text(encoding="utf-8"):
            counts["updated"]+=1
            if check: pending.append(rel)
            else: paths[rel].write_text(updated,encoding="utf-8")
    # Reciprocal hreflang must point exclusively to real, indexable editions.
    for url,h in indexable.items():
        for a in h.links:
            if not a.get("hreflang"): continue
            dest=a.get("href")
            if dest not in indexable or not any(back.get("hreflang") and back.get("href")==url
                   for back in indexable[dest].links):
                raise ValueError(f"{url}: nonreciprocal or held hreflang target {dest}")
    # Make all actual reviewed, indexable translations discoverable. Keep the
    # root English sitemap and existing specialist sitemaps untouched.
    ET.register_namespace("",SITEMAP_NS)
    urlset=ET.Element(f"{{{SITEMAP_NS}}}urlset")
    for u in sorted(set(locales)):
        row=ET.SubElement(urlset,f"{{{SITEMAP_NS}}}url")
        ET.SubElement(row,f"{{{SITEMAP_NS}}}loc").text=u
    sitemap=ET.tostring(urlset,encoding="utf-8",xml_declaration=True)+b"\n"
    target=site/SITEMAP_NAME
    if not target.is_file() or target.read_bytes()!=sitemap:
        if check: pending.append(SITEMAP_NAME)
        else: target.write_bytes(sitemap)
    robots=site/"robots.txt";old=robots.read_text(encoding="utf-8")
    line="Sitemap: "+BASE+"/"+SITEMAP_NAME
    if line not in old.splitlines():
        if check: pending.append("robots.txt")
        else: robots.write_text(old.rstrip()+"\n"+line+"\n",encoding="utf-8")
    coverage=set()
    for entry in (old.rstrip()+"\n"+line).splitlines():
        if not entry.startswith("Sitemap: "+BASE+"/"): continue
        name=entry.removeprefix("Sitemap: "+BASE+"/")
        if name==SITEMAP_NAME: coverage.update(locales);continue
        path=site/name
        if not path.is_file(): raise ValueError(f"Missing declared sitemap: {name}")
        coverage.update(e.text for e in ET.parse(path).findall(".//{*}loc"))
    missing=set(indexable)-coverage;extra=coverage-set(indexable)
    if missing or extra: raise ValueError(f"Sitemap coverage mismatch: missing {sorted(missing)[:5]}, extra {sorted(extra)[:5]}")
    print(f"SEO heads: {counts['indexable']} indexable, {counts['held']} intentionally held, "
          f"{counts['updated']} updated, {len(locales)} translated sitemap URLs.")
    if pending: raise SystemExit("Incomplete public metadata: "+", ".join(pending[:15]))
    return counts

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--site",type=Path,required=True)
    p.add_argument("--check",action="store_true")
    a=p.parse_args();apply(a.site,a.check)
