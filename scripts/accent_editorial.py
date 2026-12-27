"""Accent feature: prepare EN narration before synthesis, attach published MP3 after localization."""
from pathlib import Path
from html import escape
import datetime as dt
import json
import re
from voice_sitemap import BASE, LANGS, Page, filename, prefix, NS, XHTML
from xml.etree import ElementTree as ET

SLUG = "should-actors-keep-their-natural-accent"
ROUTE = "/guides/" + SLUG + ".html"
SOURCE = "content/affiliate/accent.json"
MARKER = "data-actinguk-accent-guide"
CAPTIONS = {
    "": ("English narration (AI)", "Listen to this article", "Listen to the MP3"),
    "de": ("Englische Audiofassung (KI)", "Artikel auf Englisch anhören", "MP3 auf Englisch"),
    "fr": ("Version audio en anglais (IA)", "Écouter l’article en anglais", "MP3 en anglais"),
    "es": ("Versión de audio en inglés (IA)", "Escuchar el artículo en inglés", "MP3 en inglés"),
    "it": ("Versione audio in inglese (IA)", "Ascolta l’articolo in inglese", "MP3 in inglese"),
    "uk": ("Аудіоверсія англійською мовою (ШІ)", "Прослухати статтю англійською", "MP3 англійською"),
    "ja": ("英語音声版（AI）", "記事を英語で聴く", "英語のMP3"),
    "ko": ("영어 음성판 (AI)", "영어로 기사 듣기", "영어 MP3"),
    "zh-cn": ("英语音频版（AI）", "用英语收听文章", "英语 MP3"),
}

# Expected source URL identities bind each link to the intended claim despite
# any reordered or edited source file. Paragraph alignment is required in every locale.
CITATION_URL_TOKENS = (
    "sfp.org.pl/magazyn_filmowy", "spotlight.com/news-and-advice/getting-work/how-to-work-in-the-uk-as-a-foreign-actor",
    "spotlight.com/news-and-advice/the-spotlight-podcast/commercial-casting-auditions-podcast",
    "filmtopp.se/intervju/exclusive-interview-with-mads-mikkelsen", "rte.ie/entertainment/2021/0723/1236850-mikkelsen",
    "equity.org.uk/get-involved/networks/non-uk-born-artists-network", "principlemagazine.com/2025/06/30/julian-kostov",
    "culturaladuba.ro/special-anamaria-vartolomei", "/729C15F62F9EC9A51A33EAB5C2D05ED0",
    "scoalamamelor.ro/section/2/article/117", "dialectsarchive.com/", "accent.gmu.edu/browse/",
    "spotlight.com/news-and-advice/the-essentials/how-to-master-an-accent", "dictionary.cambridge.org/pronunciation/",
    "/93DA4EAB1F938A0506FA0FD37F525FF8", "/9F4476F3658211947AA1195D97291672", "/30DE97B8670F9806F46F5468BA40C126", "rollingstoneindia.com/mads-mikkelsen-on-acting-cartoons",
)
CITATION_LABELS = (
    "Tomasz Kot · Magazyn Filmowy", "James Pearson · Spotlight", "Alex Wheeler · Spotlight",
    "Mads Mikkelsen · Filmtopp", "Mads Mikkelsen · RTÉ", "Equity · Non-UK-Born Artists’ Network",
    "Julian Kostov · Principle", "Anamaria Vartolomei · Cultura la Dubă", "Munro & Derwing · Accent, Intelligibility and Comprehensibility",
    "Anamaria Marinca · Școala Mamelor", "International Dialects of English Archive", "George Mason University · Speech Accent Archive",
    "Laura Carroll · Spotlight", "Cambridge Dictionary · Pronunciation", "Native Language Phonology and L2 Contrasts",
    "Acoustic Cues and Listener Proficiency", "L2 Pronunciation and Task Complexity", "Mads Mikkelsen · Rolling Stone India",
)
CITATION_MAP = {
    (1,0):(0,), (1,1):(1,), (1,2):(2,),
    (2,0):(4,17), (2,1):(3,), (2,2):(5,),
    (3,0):(6,), (3,1):(7,),
    (4,0):(8,), (4,1):(9,),
    (5,1):(12,), (5,2):(10,11,13,14,15,16),
}

AUTHOR_PORTFOLIO_LABEL = {
    "": "Actor headshot portfolio", "de": "Headshot-Portfolio für Schauspieler", "fr": "Portfolio de portraits d’acteurs",
    "es": "Portfolio de retratos de actores", "it": "Portfolio di ritratti per attori", "uk": "Портфоліо акторських портретів",
    "ja": "俳優ヘッドショットのポートフォリオ", "ko": "배우 헤드샷 포트폴리오", "zh-cn": "演员头像照作品集",
}
def author_markup(raw,row,locale):
    from affiliate_editorial import esc
    author=row["author"]
    name=esc(author["name"]); org=esc(author["organisation"]); about=esc(author["url"]); website=esc(author["website"])
    bio=esc(author["bio"] if not locale else row["locales"][locale]["authorBio"])
    old='Acting UK · <time datetime="'
    assert raw.count(old)==1
    byline=f'<a href="{about}" target="_blank" rel="noopener noreferrer" class="accent-byline" itemprop="author">{name}</a> · {org} · <time datetime="'
    raw=raw.replace(old,byline,1)
    # The brief biographical note belongs outside .content, so narration remains article-only.
    box=f'<aside class="side" data-accent-author-bio="true"><p>{bio}</p><p><a href="{website}" target="_blank" rel="noopener noreferrer">{esc(AUTHOR_PORTFOLIO_LABEL[locale])}</a></p></aside>'
    assert raw.count("</article>")==1
    raw=raw.replace("</article>",box+"</article>",1)
    pattern=r'(<script type="application/ld\+json">)(.*?)(</script>)'
    def enrich(m):
        schema=json.loads(m[2])
        schema["author"]={"@type":"Person","name":author["name"],"url":author["url"],
            "worksFor":{"@type":"Organization","name":author["organisation"],"url":"https://www.kirill.co.uk/"}}
        assert schema["publisher"]["name"]=="Acting UK"
        payload=json.dumps(schema,ensure_ascii=False).replace("<","\\u003c")
        return m[1]+payload+m[3]
    raw,n=re.subn(pattern,enrich,raw,count=1,flags=re.S)
    assert n==1
    return raw

def read_feature(source):
    from affiliate_editorial import safe_text, url_ok
    row = json.loads((source/SOURCE).read_text(encoding="utf-8"))
    assert row["kind"] == "accent" and row["slug"] == SLUG
    author=row["author"]
    assert author["name"]=="Kirill Kozlov" and author["organisation"]=="Kirill Kozlov Photography"
    assert author["url"]=="https://www.kirill.co.uk/about-me" and author["website"]=="https://www.kirill.co.uk/headshot-photographer/actor"
    safe_text(author["bio"])
    assert all(safe_text(d["authorBio"]) for d in row["locales"].values())
    assert dt.date.fromisoformat(row["date"]).isoformat() == row["date"]
    assert set(row["locales"]) == set(LANGS)-{""}
    for doc in [row,*row["locales"].values()]:
        safe_text(doc["title"]); safe_text(doc["description"])
        assert len(doc["sections"]) >= 5
        for section in doc["sections"]:
            safe_text(section["heading"])
            assert section["paragraphs"] and all(safe_text(p) for p in section["paragraphs"])
    assert len(row["sources"]) == len(CITATION_URL_TOKENS)
    assert all(t in ref["url"] for t,ref in zip(CITATION_URL_TOKENS,row["sources"]))
    assert sorted(i for indexes in CITATION_MAP.values() for i in indexes)==list(range(len(CITATION_URL_TOKENS)))
    expected_counts = [len(s["paragraphs"]) + (1 if i == 5 else 0) for i, s in enumerate(row["sections"])]
    assert all([len(s["paragraphs"]) for s in d["sections"]] == expected_counts for d in row["locales"].values())
    for ref in row["sources"]:
        assert url_ok(ref["url"]) and safe_text(ref["support"])
    return row

def page(row, locale, rows, edition="", fallback=False):
    from affiliate_editorial import page_html, LABELS, esc
    raw = page_html(row, locale, rows, [], row["date"], edition)
    # Place each named source directly after the claim it supports, not in a
    # standalone reference panel. Reference links are excluded from narration.
    # Stable reviewed URL order is checked in read_feature; labels are titles,
    # interviewees or named institutions, not generic numbered links.
    refs = ' '.join(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer">{esc(LABELS[locale][9])} {i+1}</a>' for i,s in enumerate(row["sources"]))
    assert raw.count("<p>"+refs+"</p>") == 1
    raw = raw.replace("<p>"+refs+"</p>", "",1)
    selected = row if not locale else row["locales"][locale]
    for (section, paragraph), indexes in CITATION_MAP.items():
        p = '<p>'+esc(selected["sections"][section]["paragraphs"][paragraph])+'</p>'
        assert raw.count(p)==1, (locale,section,paragraph)
        links = ' · '.join(f'<a href="{esc(row["sources"][i]["url"])}" target="_blank" rel="noopener noreferrer">{esc(CITATION_LABELS[i])}</a>' for i in indexes)
        raw = raw.replace(p,p[:-4]+' <span class="voice-reference">('+links+')</span></p>',1)
    assert all(raw.count('href="'+esc(ref["url"])+'"')==1 for ref in row["sources"])
    if fallback:
        assert not locale
        raw = re.sub(r'<link rel="alternate" hreflang="[^"]+" href="[^"]+">', "", raw)
        raw = re.sub(r'<details class="language-chip">.*?</details>', "", raw, count=1, flags=re.S)
        raw = re.sub(r'<p><strong>Language</strong>.*?</p>', "", raw, count=1, flags=re.S)
    return author_markup(raw,row,locale)

def prepare(source,site):
    row = read_feature(source)
    path = filename(site,"",ROUTE)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(page(row,"",[row],fallback=True),encoding="utf-8")

def audio_href(site):
    path = site/"assets/audio/manifest.json"
    if not path.is_file(): return None
    rows = [r for r in json.loads(path.read_text()).get("articles",[]) if r["article"] == ROUTE]
    if not rows: return None
    assert len(rows) == 1
    row = rows[0]; href = row["audio"]
    assert re.fullmatch(r"/assets/audio/[a-f0-9]{64}\.mp3", href)
    actual=site/href.lstrip("/")
    assert actual.is_file() and actual.stat().st_size == row["bytes"] and row["duration_seconds"] > 3
    return href

def attach_player(raw, locale, href):
    if not href:return raw
    assert "class=\"article-audio" not in raw
    label,aria,fallback = (escape(s,quote=True) for s in CAPTIONS[locale])
    classes = "article-audio" + (" voice-english-audio" if locale else "")
    player = f'<section class="{classes}" aria-label="{label}"><p class="voice-audio-language">{label}</p><audio controls preload="metadata" aria-label="{aria}"><source src="{href}" type="audio/mpeg"><a href="{href}">{fallback}</a></audio></section>'
    assert raw.count("</h1>") == 1
    return raw.replace("</h1>","</h1>"+player,1).replace("</head>",'<link rel="stylesheet" href="/assets/article-audio.css?v=20261125-2"></head>',1).replace("</body>",'<script src="/assets/article-audio.js?v=20261125-2" defer></script></body>',1)

def finalize(source, site, fallback=False):
    from affiliate_editorial import LABELS, doc, route, esc
    row = read_feature(source)
    href = audio_href(site)
    data = json.loads((source/"content/affiliate/guides.json").read_text())
    rows = [row] if fallback else [*data["records"],row]
    locales = [""] if fallback else list(LANGS)
    expected = {LANGS[k]:BASE+prefix(k)+ROUTE for k in locales}
    expected["x-default"] = BASE+ROUTE
    xml=ET.Element(f"{{{NS}}}urlset")
    for locale in locales:
        guides=filename(site,locale,"/guides/")
        raw=guides.read_text()
        m=re.search(r'<html\b[^>]*?\s(data-au-edition="[^"]*")',raw)
        assert not locale or m
        rendered = attach_player(page(row,locale,rows," "+m[1] if m else "",fallback),locale,href)
        object_=Page(rendered)
        assert object_.canon == [BASE+prefix(locale)+ROUTE] and object_.lang == LANGS[locale] and not object_.held
        assert (not object_.alts if fallback else (len(object_.alts)==10 and dict(object_.alts)==expected))
        filename(site,locale,ROUTE).write_text(rendered,encoding="utf-8")
        # Link placed on the guide index and each of the exactly three previous guides.
        for related in [guides,*[filename(site,locale,route(other)) for other in rows if other != row]]:
            old=related.read_text()
            assert not Page(old).held
            anchor='</p>'
            block=f'<p {MARKER}="true"><a href="{prefix(locale)+ROUTE}">{esc(doc(row,locale)["title"])}</a></p>'
            if MARKER not in old:
                pat=r'(<p\b[^>]*\bclass="lead"[^>]*>.*?</p>)'
                new,n=re.subn(pat,lambda m:m[1]+block,old,count=1,flags=re.S)
                assert n == 1, related
                related.write_text(new,encoding="utf-8")
            else:
                assert block in old
        item=ET.SubElement(xml,f"{{{NS}}}url")
        ET.SubElement(item,f"{{{NS}}}loc").text=BASE+prefix(locale)+ROUTE
        ET.SubElement(item,f"{{{NS}}}lastmod").text=row["date"]
        if not fallback:
            for lang,url in expected.items():
                ET.SubElement(item,f"{{{XHTML}}}link",{"rel":"alternate","hreflang":lang,"href":url})
    ET.register_namespace("",NS);ET.register_namespace("xhtml",XHTML);ET.indent(xml,space="  ")
    (site/"accent-sitemap.xml").write_bytes(ET.tostring(xml,encoding="utf-8",xml_declaration=True)+b"\n")
    robots=site/"robots.txt"
    raw=robots.read_text()
    directive=f"Sitemap: {BASE}/accent-sitemap.xml"
    if directive not in raw:robots.write_text(raw.rstrip()+"\n"+directive+"\n")
    print(f"Accent feature: {len(locales)} editions, {'MP3 linked' if href else 'text only; narration pending'}")

if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("prepare","overlay","fallback"))
    p.add_argument("--source",required=True,type=Path)
    p.add_argument("--site",required=True,type=Path)
    a=p.parse_args()
    if a.mode == "prepare":prepare(a.source,a.site)
    else:finalize(a.source,a.site,a.mode=="fallback")

