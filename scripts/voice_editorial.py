"""Generate source-locked evergreen voice editorial pages and link them from the built hub."""
import argparse, json, re, sys
from datetime import date
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0,str(Path(__file__).resolve().parent/"i18n"))
from static_locale import extract,render

ORIGIN="https://actinguk.com"
HUB="/voice-acting-jobs/"
CATEGORIES={"craft","rights","history"}
# label order: skip, navigation, home, hub, breadcrumb, kicker, related, about, editorial, contact, privacy, jobs, agencies
LABELS={
"en":("Skip to content","Main navigation","Home","Voice acting jobs","Breadcrumb","Acting UK / Voice and audio","Explore more","About","Editorial policy","Contact","Privacy","Find voice jobs","Voice agencies"),
"de":("Zum Inhalt springen","Hauptnavigation","Startseite","Voiceover-Jobs","Navigationspfad","Acting UK / Stimme und Audio","Weiter entdecken","Über uns","Redaktionelle Grundsätze","Kontakt","Datenschutz","Voiceover-Jobs finden","Sprecheragenturen"),
"fr":("Aller au contenu","Navigation principale","Accueil","Emplois de voix off","Fil d’Ariane","Acting UK / Voix et audio","Découvrir davantage","À propos","Politique éditoriale","Contact","Confidentialité","Trouver des emplois de voix","Agences de voix"),
"es":("Saltar al contenido","Navegación principal","Inicio","Empleo de voz","Ruta de navegación","Acting UK / Voz y audio","Explorar más","Quiénes somos","Política editorial","Contacto","Privacidad","Encontrar empleos de voz","Agencias de voz"),
"it":("Vai al contenuto","Navigazione principale","Home","Lavoro di voce","Percorso di navigazione","Acting UK / Voce e audio","Scopri di più","Chi siamo","Politica editoriale","Contatti","Privacy","Trova lavoro di voce","Agenzie vocali"),
"uk":("Перейти до змісту","Головна навігація","Головна","Робота з голосом","Навігаційний шлях","Acting UK / Голос та аудіо","Дізнатися більше","Про нас","Редакційна політика","Контакти","Конфіденційність","Знайти роботу з голосом","Голосові агенції"),
"ja":("本文へ移動","メインナビゲーション","ホーム","声優の仕事","パンくずリスト","Acting UK / 声と音声","さらに見る","サイトについて","編集方針","お問い合わせ","プライバシー","声の仕事を探す","声優事務所"),
"ko":("본문으로 이동","주 메뉴","홈","음성 연기 일자리","탐색 경로","Acting UK / 음성과 오디오","더 알아보기","소개","편집 정책","문의","개인정보 보호","음성 일자리 찾기","음성 에이전시"),
"zh-cn":("跳至内容","主导航","首页","配音工作","面包屑导航","Acting UK / 声音与音频","查看更多","关于我们","编辑方针","联系我们","隐私","寻找配音工作","配音经纪机构"),
}
REF_LABEL={"en":"Source","de":"Quelle","fr":"Source","es":"Fuente","it":"Fonte","uk":"Джерело","ja":"出典","ko":"출처","zh-cn":"来源"}
def esc(x):return escape(str(x),quote=True)
def url_ok(url):
    p=urlsplit(url)
    return p.scheme=="https" and bool(p.hostname) and "." in p.hostname and not p.username and not p.password and not re.search(r"\s",url)
def txt(s):
    if not isinstance(s,str) or not s.strip():raise ValueError("Missing article text")
    return s.strip()
def doc(rec,edition):
    d=rec if edition=="en" else rec["locales"][edition]
    return txt(d["title"]),txt(d["description"]),d["sections"]
def path(rec):
    return HUB+rec["slug"]+".html"
def validate(data,root):
    date.fromisoformat(data["date"])
    rows=data["records"]
    if not isinstance(rows,list) or len(rows)!=4:raise ValueError("Expected four launch articles")
    if sorted(r["category"] for r in rows)!=["craft","craft","history","rights"]:raise ValueError("Expected two craft, one rights and one history article")
    seen=set()
    for r in rows:
        slug=r["slug"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug) or slug in seen or r["category"] not in CATEGORIES:raise ValueError("Invalid article slug/category")
        seen.add(slug)
        if set(r["locales"])!=set(LABELS)-{"en"}:raise ValueError("All eight locale texts required for "+slug)
        if len(r["sections"])<3 or len(r["sources"])<2 or not all(url_ok(s["url"]) and txt(s["support"]) for s in r["sources"]):raise ValueError("Insufficient sections/provenance "+slug)
        for locale in LABELS:
            title,deck,sections=doc(r,locale)
            if len(sections)!=len(r["sections"]):raise ValueError("Section mismatch "+slug)
            for en,local in zip(r["sections"],sections):
                txt(local["heading"])
                if len(local["paragraphs"])!=len(en["paragraphs"]) or not all(txt(p) for p in local["paragraphs"]):raise ValueError("Paragraph mismatch "+slug)
                if len(local.get("links",[]))!=len(en.get("links",[])):raise ValueError("Link mismatch")
                for a,b in zip(en.get("links",[]),local.get("links",[])):
                    if not url_ok(a["url"]) or a["url"]!=b["url"] or not txt(b["label"]):raise ValueError("Invalid source link")
        refs=r.get("references",{})
        if not isinstance(refs,dict):raise ValueError("Invalid citation map")
        for key,indices in refs.items():
            if not re.fullmatch(r"[0-9]+:[0-9]+",key) or not isinstance(indices,list) or not indices or len(indices)!=len(set(indices)):raise ValueError("Invalid citation list")
            si,pi=map(int,key.split(":"))
            if si>=len(r["sections"]) or pi>=len(r["sections"][si]["paragraphs"]) or any(type(i) is not int or not 0<=i<len(r["sources"]) for i in indices):raise ValueError("Citation outside source/article bounds")
        im=r.get("image")
        if im:
            if not re.fullmatch(r"/assets/[a-zA-Z0-9_./-]+\.(?:jpg|jpeg|png|webp)",im["path"]) or ".." in im["path"].split("/") or not (root/im["path"].lstrip("/")).is_file():raise ValueError("Missing image "+slug)
            for k in ("alt","caption","credit","license"):txt(im[k])
            if not all(url_ok(im[k]) for k in ("source","licenseUrl")):raise ValueError("Missing official image provenance")
            if any(not txt(r["locales"][locale]["imageAlt"]) or not txt(r["locales"][locale]["imageCaption"]) for locale in r["locales"]):raise ValueError("Missing translated image alt or caption")
def display_date(value,locale):
    d=date.fromisoformat(value)
    if locale=="en":
        suffix="th" if 11<=d.day%100<=13 else {1:"st",2:"nd",3:"rd"}.get(d.day%10,"th")
        return f"{d.day}{suffix} {d.strftime('%B')} {d.year}"
    if locale in ("ja","zh-cn"):return f"{d.year}年{d.month}月{d.day}日"
    if locale=="ko":return f"{d.year}년 {d.month}월 {d.day}일"
    if locale in ("de","uk"):return d.strftime("%d.%m.%Y")
    return d.strftime("%d/%m/%Y")
def html_page(r,locale,date_value,langs):
    lab=LABELS[locale]
    title,deck,sects=doc(r,locale)
    route=path(r)
    url=ORIGIN+route
    lang=langs[locale]
    org={"@type":"Organization","name":"Acting UK","url":ORIGIN+"/"}
    schema={"@context":"https://schema.org","@graph":[{"@type":"Article","headline":title,"description":deck,"url":url,"inLanguage":lang,"datePublished":date_value,"dateModified":date_value,"author":org,"publisher":org,"mainEntityOfPage":{"@type":"WebPage","@id":url}},{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":lab[2],"item":ORIGIN+"/"},{"@type":"ListItem","position":2,"name":lab[3],"item":ORIGIN+HUB},{"@type":"ListItem","position":3,"name":title,"item":url}]}]}
    figure=""
    im=r.get("image")
    image_meta=""
    if im:
        d=r if locale=="en" else r["locales"][locale]
        alt=d.get("imageAlt",im["alt"])
        credit=d.get("imageCredit",im["credit"])
        caption=im["caption"] if locale=="en" else d["imageCaption"]
        image_meta=f'<meta property="og:image" content="{esc(ORIGIN+im["path"])}">\n<meta property="og:image:alt" content="{esc(alt)}">\n'
        schema["@graph"][0]["image"]=ORIGIN+im["path"]
        dims=(f' width="{int(im["width"])}" height="{int(im["height"])}"' if im.get("width") and im.get("height") else "")
        license_label=({"de":"Gemeinfrei","fr":"Domaine public","es":"Dominio público","it":"Pubblico dominio","uk":"Суспільне надбання","ja":"パブリックドメイン","ko":"퍼블릭 도메인","zh-cn":"公有领域"}.get(locale,im["license"]) if im["license"]=="Public domain" else im["license"])
        figure=f'<figure class="voice-story-image"><img src="{esc(im["path"])}" alt="{esc(alt)}"{dims} loading="lazy"><figcaption>{esc(caption)} · <a href="{esc(im["source"])}" target="_blank" rel="noopener noreferrer">{esc(credit)}</a> · <a href="{esc(im["licenseUrl"])}" target="_blank" rel="noopener noreferrer">{esc(license_label)}</a></figcaption></figure>'
    body=""
    refs=r.get("references",{})
    for si,sec in enumerate(sects):
        body+=f'<h2>{esc(sec["heading"])}</h2>'
        for pi,p in enumerate(sec["paragraphs"]):
            links=""
            for i in refs.get(f"{si}:{pi}",[]):
                label=REF_LABEL[locale]+" "+str(i+1)
                links+=f'<sup class="voice-reference"><a href="{esc(r["sources"][i]["url"])}" aria-label="{esc(label)}" target="_blank" rel="noopener noreferrer">{i+1}</a></sup>'
            body+=f'<p>{esc(p)}{links}</p>'
        for a in sec.get("links",[]):body+=f'<p><a href="{esc(a["url"])}" target="_blank" rel="noopener noreferrer">{esc(a["label"])}</a></p>'
    return f'''<!doctype html>
<html lang="{esc(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | Acting UK</title>
<meta name="description" content="{esc(deck)}">
<link rel="canonical" href="{esc(url)}">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(deck)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:site_name" content="Acting UK">
{image_meta}<meta name="theme-color" content="#E6EFF0">
<link rel="stylesheet" href="/assets/article.css">
<link rel="stylesheet" href="/assets/voice-acting.css">
<script type="application/ld+json">{json.dumps(schema,ensure_ascii=False).replace("<",chr(92)+"u003c")}</script>
</head>
<body>
<a class="skip" href="#main">{esc(lab[0])}</a>
<header><div class="wrap nav"><a class="logo" href="/">Acting<span> UK</span></a><nav class="navlinks" aria-label="{esc(lab[1])}"><a href="/">{esc(lab[2])}</a><a href="{HUB}">{esc(lab[3])}</a></nav></div></header>
<main id="main" class="wrap voice-story">
<nav class="crumb" aria-label="{esc(lab[4])}"><a href="/">{esc(lab[2])}</a><span>›</span><a href="{HUB}">{esc(lab[3])}</a><span>›</span><span aria-current="page">{esc(title)}</span></nav>
<article>
<div class="hero"><span class="eyebrow">{esc(lab[5])}</span><h1>{esc(title)}</h1><p class="lead">{esc(deck)}</p><p class="voice-story-date"><time datetime="{esc(date_value)}">{esc(display_date(date_value,locale))}</time></p></div>
{figure}<div class="layout"><div class="content">{body}</div><aside class="side"><h2>{esc(lab[6])}</h2><a href="{HUB}">{esc(lab[3])}</a><a href="{HUB}#jobs">{esc(lab[11])}</a><a href="{HUB}#agencies">{esc(lab[12])}</a></aside></div>
</article>
</main>
<footer class="wrap footer"><div><a class="logo" href="/">Acting<span> UK</span></a></div><div><a href="/about/">{esc(lab[7])}</a> · <a href="/editorial-policy/">{esc(lab[8])}</a> · <a href="/contact/">{esc(lab[9])}</a> · <a href="/privacy/">{esc(lab[10])}</a></div></footer>
<script src="/assets/analytics.js" defer></script>
</body>
</html>
'''
def prepare(root,data):
    validate(data,root)
    langs={"en":"en-GB",**{k:v["lang"] for k,v in json.loads((root/"scripts/i18n/locales.json").read_text()).items()}}
    updates={}
    for r in data["records"]:
        route=path(r)
        en=html_page(r,"en",data["date"],langs)
        updates[root/route.lstrip("/")]=en
        lock=extract(en)
        for locale in LABELS:
            if locale=="en":continue
            local=extract(html_page(r,locale,data["date"],langs))
            if [(k,v["kind"]) for k,v in lock["segments"].items()]!=[(k,v["kind"]) for k,v in local["segments"].items()]:raise ValueError("Translated segment structure mismatch")
            pack={"schema":1,"route":route,"locale":locale,"reviewed":True,"source_sha256":lock["source_sha256"],"translations":{k:v["source"] for k,v in local["segments"].items()}}
            render(en,pack,langs[locale])
            updates[root/f"scripts/i18n/static-reviewed/voice-editorial-{r['slug']}.{locale}.json"]=json.dumps(pack,ensure_ascii=False,indent=2)+"\n"
    sitemap=root/"sitemap.xml"
    s=sitemap.read_text()
    for r in data["records"]:
        url=ORIGIN+path(r)
        if f"<loc>{url}</loc>" not in s:
            s=s.replace("</urlset>",f"<url><loc>{url}</loc><lastmod>{data['date']}</lastmod></url>\n</urlset>",1)
    updates[sitemap]=s
    for dest,content in updates.items():dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(content,encoding="utf-8")
    print(f"Generated {len(updates)-1} reviewed source/translation files; sitemap updated.")
class Meta(HTMLParser):
    def __init__(self,raw):
        super().__init__(convert_charrefs=True);self.title="";self.h1=False;self.description=None;self.canonical=None;self.noindex=False;self.lang=None;self.jsonld=0
        self.feed(raw)
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t=="html":self.lang=a.get("lang")
        if t=="script" and a.get("type")=="application/ld+json":self.jsonld+=1
        if t=="h1":self.h1=True
        if t=="link" and a.get("rel")=="canonical":self.canonical=a.get("href")
        if t=="meta" and a.get("name")=="description":self.description=a.get("content")
        if t=="meta" and a.get("name")=="robots" and "noindex" in a.get("content",""):self.noindex=True
    def handle_endtag(self,t):
        if t=="h1":self.h1=False
    def handle_data(self,d):
        if self.h1:self.title+=d
def overlay(site,data):
    for locale in LABELS:
        prefix="" if locale=="en" else "/"+locale
        hub=site/(prefix+HUB+"index.html").lstrip("/")
        if not hub.is_file():continue
        raw=hub.read_text(encoding="utf-8")
        if "data-voice-editorial-rendered" in raw:raise ValueError("Editorial overlay already rendered")
        if Meta(raw).noindex:continue
        for category in CATEGORIES:
            cards=""
            for r in data["records"]:
                if r["category"]!=category:continue
                route=prefix+path(r)
                target=site/route.lstrip("/")
                if not target.is_file():raise ValueError("Missing article "+route)
                article_raw=target.read_text(encoding="utf-8")
                m=Meta(article_raw)
                if m.noindex:continue
                if m.canonical!=ORIGIN+route or not m.title.strip() or not m.description:raise ValueError("Wrong editorial canonical or title "+route)
                im=r.get("image")
                if locale!="en" and not m.jsonld:
                    lab=LABELS[locale]
                    org={"@type":"Organization","name":"Acting UK","url":ORIGIN+"/"}
                    graph={"@context":"https://schema.org","@graph":[{"@type":"Article","headline":m.title.strip(),"description":m.description,"url":m.canonical,"inLanguage":m.lang,"datePublished":data["date"],"dateModified":data["date"],"author":org,"publisher":org,"mainEntityOfPage":{"@type":"WebPage","@id":m.canonical}},{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":lab[2],"item":ORIGIN+prefix+"/"},{"@type":"ListItem","position":2,"name":lab[3],"item":ORIGIN+prefix+HUB},{"@type":"ListItem","position":3,"name":m.title.strip(),"item":m.canonical}]}]}
                    if im:graph["@graph"][0]["image"]=ORIGIN+im["path"]
                    if not m.lang or article_raw.count("</head>")!=1:raise ValueError("Missing article locale/head")
                    block='<script type="application/ld+json">'+json.dumps(graph,ensure_ascii=False).replace("<",chr(92)+"u003c")+'</script>'
                    target.write_text(article_raw.replace("</head>",block+"</head>",1),encoding="utf-8")
                thumbnail=""
                if im:
                    # Use a small, uncropped derivative when present; keep the original
                    # photograph on the article and in its social/search metadata.
                    original=Path(im["path"])
                    thumb=original.with_name(original.stem+"-thumb"+original.suffix).as_posix()
                    src=thumb if (site/thumb.lstrip("/")).is_file() else im["path"]
                    thumbnail=f'<img class="voice-editorial-thumb" src="{esc(src)}" alt="" loading="lazy" decoding="async" width="160" height="100">'
                cards+=f'<div class="voice-editorial-card"><a href="{esc(route)}">{thumbnail}<span>{esc(m.title.strip())}</span></a><p>{esc(m.description)}</p></div>'
            if cards:
                pattern=r'(<section\b[^>]*\bid="'+category+r'"[^>]*>.*?)(</section>)'
                raw,n=re.subn(pattern,lambda m:m[1]+'<div class="voice-editorial-cards" data-voice-editorial-rendered="true">'+cards+'</div>'+m[2],raw,flags=re.S,count=1)
                if n!=1:raise ValueError("Missing hub section "+category)
        hub.write_text(raw,encoding="utf-8")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["prepare","overlay"]);p.add_argument("--source",type=Path,required=True);p.add_argument("--site",type=Path);a=p.parse_args()
    data=json.loads((a.source/"content/voice/editorial.json").read_text())
    if a.mode=="prepare":prepare(a.source,data)
    else:validate(data,a.source);overlay(a.site,data)
