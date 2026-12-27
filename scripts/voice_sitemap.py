"""Post-localisation voice SEO: genuine alternates, context links and an isolated sitemap."""
from __future__ import annotations
import argparse
import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = "https://actinguk.com"
LANGS = {"":"en-GB","de":"de","fr":"fr","es":"es","it":"it","uk":"uk","ja":"ja","ko":"ko","zh-cn":"zh-CN"}
ROUTES = (
    "/voice-acting-jobs/",
    "/voice-acting-jobs/voice-acting-pay-uk.html",
    "/voice-acting-jobs/video-game-voice-acting.html",
    "/voice-acting-jobs/ai-voice-cloning-performer-rights-uk.html",
    "/voice-acting-jobs/hitchcock-blackmail-1929-history-of-voice-acting.html",
)
NS="http://www.sitemaps.org/schemas/sitemap/0.9"
XHTML="http://www.w3.org/1999/xhtml"
# Home, three context links (jobs / agents / guides)
LABELS={
"":("Home","Find paid voice acting jobs and auditions","Explore verified voice talent agencies","Explore voice acting guides and advice"),
"de":("Startseite","Bezahlte Voiceover-Jobs und Castings finden","Geprüfte Sprecheragenturen entdecken","Ratgeber und Tipps für Sprecherinnen und Sprecher"),
"fr":("Accueil","Trouver des emplois et auditions de voix off rémunérés","Découvrir les agences de voix vérifiées","Découvrir les guides et conseils sur la voix"),
"es":("Inicio","Encontrar trabajos y audiciones de voz remunerados","Explorar agencias de voz verificadas","Consultar guías y consejos de interpretación vocal"),
"it":("Home","Trova lavori e provini retribuiti per voci","Esplora le agenzie vocali verificate","Scopri guide e consigli per la recitazione vocale"),
"uk":("Головна","Знайти оплачувану роботу та прослуховування з озвучування","Переглянути перевірені агентства голосових талантів","Дізнатися більше про озвучування: посібники та поради"),
"ja":("ホーム","有償の声優・ナレーション求人とオーディションを探す","確認済みの声優・音声タレント事務所を見る","声の演技に関するガイドとアドバイス"),
"ko":("홈","유급 성우·보이스오버 일자리 및 오디션 찾기","검증된 성우 에이전시 둘러보기","음성 연기 가이드와 조언 살펴보기"),
"zh-cn":("首页","查找有偿配音工作和试音机会","查看已核实的配音经纪机构","阅读配音表演指南和建议"),
}
CONTEXT=(("/casting-opportunities/","#jobs"),("/agents/","#agencies"),("/guides/","#craft"))

def prefix(locale): return "/"+locale if locale else ""
def filename(site, locale, route):
    p=prefix(locale)+route
    return site/(p.lstrip("/")+("index.html" if p.endswith("/") else ""))

class Page(HTMLParser):
    def __init__(self, raw):
        super().__init__(convert_charrefs=True)
        self.head=False;self.lang=None; self.canon=[];self.alts=[];self.robots=[];self.meta={};self.links=set(); self.schema_count=0
        self.feed(raw);self.close()
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=="html":self.lang=a.get("lang")
        if tag=="head":self.head=True
        if tag=="a" and a.get("href"):self.links.add(a["href"])
        if not self.head:return
        if tag=="link" and a.get("rel")=="canonical":self.canon.append(a.get("href"))
        if tag=="link" and a.get("rel")=="alternate" and a.get("hreflang"):self.alts.append((a["hreflang"],a.get("href")))
        if tag=="meta":
            k=a.get("name") or a.get("property")
            if k:
                self.meta[k]=a.get("content","")
                if k.lower() in ("robots","googlebot","bingbot"):self.robots.append(a.get("content",""))
        if tag=="script" and a.get("type")=="application/ld+json":self.schema_count+=1
    def handle_endtag(self,tag):
        if tag=="head":self.head=False
    @property
    def held(self):
        return any(re.search(r"\b(?:noindex|none)\b",r.lower()) for r in self.robots)

def canonical(page,locale,route):
    want=BASE+prefix(locale)+route
    if page.canon!=[want] or page.lang!=LANGS[locale]:
        raise ValueError(f"Invalid voice canonical or language: {want}")
    return want

def pages(site):
    groups={}
    for route in ROUTES:
        group={}
        for locale in LANGS:
            path=filename(site,locale,route)
            if not path.is_file():
                if not locale:raise ValueError(f"Missing English voice page {route}")
                print(f"Voice SEO: locale not published: {locale} {route}")
                continue
            raw=path.read_text(encoding="utf-8"); p=Page(raw)
            if p.held:
                if not locale:raise ValueError(f"English voice page held: {route}")
                print(f"Voice SEO: locale held/noindex: {locale} {route}")
                continue
            canonical(p,locale,route)
            group[locale]=(path,raw,p)
        expected={LANGS[l]:BASE+prefix(l)+route for l in group}
        expected["x-default"]=BASE+route
        for l,(_,_,p) in group.items():
            if len(p.alts)!=len(expected) or dict(p.alts)!=expected:
                raise ValueError(f"Nonreciprocal or duplicate voice hreflang: {l or 'en'} {route}")
        groups[route]=group
    return groups

def enrich(site,groups):
    for locale,(p,raw,d) in groups[ROUTES[0]].items():
        if locale and not d.schema_count:
            title=d.meta.get("og:title"); desc=d.meta.get("description")
            if not title or not desc or raw.count("</head>")!=1:raise ValueError("Missing reviewed hub metadata")
            url=canonical(d,locale,ROUTES[0])
            graph={"@context":"https://schema.org","@graph":[
              {"@type":"CollectionPage","name":title,"description":desc,"url":url,"inLanguage":LANGS[locale],"publisher":{"@type":"Organization","name":"Acting UK","url":BASE+"/"}},
              {"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":LABELS[locale][0],"item":BASE+prefix(locale)+"/"},{"@type":"ListItem","position":2,"name":title,"item":url}]}]}
            markup='<script type="application/ld+json">'+json.dumps(graph,ensure_ascii=False).replace("<","\\u003c")+"</script>"
            p.write_text(raw.replace("</head>",markup+"</head>",1),encoding="utf-8")
        for i,(route,fragment) in enumerate(CONTEXT):
            f=filename(site,locale,route)
            if not f.is_file():continue
            original=f.read_text(encoding="utf-8"); page=Page(original)
            if page.held:continue
            canonical(page,locale,route)
            href=prefix(locale)+ROUTES[0]+fragment
            localhub=prefix(locale)+ROUTES[0]
            if any(h==localhub or h.startswith(localhub+"#") for h in page.links):continue
            # Insert directly after the existing lead, no raw source changes or new external links.
            pattern=r'(<p\b[^>]*\bclass="lead"[^>]*>.*?</p>)'
            link='<p class="voice-contextual-link"><a href="'+html.escape(href,quote=True)+'">'+html.escape(LABELS[locale][i+1])+'</a></p>'
            out,n=re.subn(pattern,lambda m:m[1]+link,original,flags=re.S,count=1)
            if n!=1:raise ValueError(f"No contextual link location {route} {locale}")
            f.write_text(out,encoding="utf-8")

def generate(site):
    site=Path(site)
    original=(site/"sitemap.xml").read_bytes()
    groups=pages(site)  # Validate all relationships before modifying any files.
    enrich(site,groups)
    ET.register_namespace("",NS); ET.register_namespace("xhtml",XHTML)
    root=ET.Element(f"{{{NS}}}urlset"); seen=set()
    for route,group in groups.items():
        for locale,(_,_,p) in group.items():
            url=canonical(p,locale,route)
            if url in seen:raise ValueError(f"Duplicate {url}")
            seen.add(url)
            row=ET.SubElement(root,f"{{{NS}}}url")
            ET.SubElement(row,f"{{{NS}}}loc").text=url
            for language,href in p.alts:
                ET.SubElement(row,f"{{{XHTML}}}link",{"rel":"alternate","hreflang":language,"href":href})
    ET.indent(root,space="  ")
    (site/"voice-sitemap.xml").write_bytes(ET.tostring(root,encoding="utf-8",xml_declaration=True)+b"\n")
    if original!=(site/"sitemap.xml").read_bytes():raise ValueError("Root sitemap changed")
    print(f"Voice sitemap: {len(seen)} reviewed canonical URLs; root sitemap unchanged.")
    return len(seen)

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--site",type=Path,required=True);a=ap.parse_args();generate(a.site)
