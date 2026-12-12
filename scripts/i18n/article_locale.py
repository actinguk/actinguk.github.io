"""Extract and render trusted editorial translation data, not arbitrary HTML."""
import argparse
from datetime import date
from hashlib import sha256
from html import escape, unescape
import json, re
from pathlib import Path

ROUTE=re.compile(r"/(?:news|london-fringe-theatre)/[a-z0-9][a-z0-9-]*\.html\Z")
LOCALES=("de","fr","es","ko","zh-cn","ja","it","uk")
ORIGIN="https://actinguk.com"
LANGS={"zh-cn":"zh-CN",**{k:k for k in LOCALES if k!="zh-cn"}}
CONTENT=re.compile(r'(<div class="content">)((?:\s*<p>[^<]+</p>)+)(?=\s*<(?:aside class="actor-takeaway"|div class="sources"))',re.S)
TAKEAWAY=re.compile(r'(<aside class="actor-takeaway">\s*<h2>)([^<]+)(</h2>\s*<p>)([^<]+)(</p>\s*</aside>)')
FIELDS={
"de":("Zum Inhalt springen","Hauptnavigation","Brotkrümelnavigation","Startseite","Branchennews","Londons freie Theaterszene","Journal","Redaktion von Acting UK","Bildquelle","Lizenz","Quellen und weitere Informationen","Primärquelle","Weitere Informationen","Was das für Schauspielschaffende bedeutet"),
"fr":("Aller au contenu","Navigation principale","Fil d’Ariane","Accueil","Actualité du secteur","Théâtre indépendant à Londres","Journal","La rédaction d’Acting UK","Source de l’image","Licence","Sources et compléments d’information","Source principale","Complément d’information","Ce que cela signifie pour les comédiens"),
"es":("Saltar al contenido","Navegación principal","Ruta de navegación","Inicio","Noticias del sector","Teatro independiente de Londres","Diario","Redacción de Acting UK","Fuente de la imagen","Licencia","Fuentes y más información","Fuente principal","Más información","Qué significa para los intérpretes"),
"ko":("본문 바로가기","주 메뉴","현재 위치","홈","업계 소식","런던 프린지","저널","Acting UK 편집부","이미지 출처","라이선스","출처 및 추가 정보","주요 출처","추가 정보","배우에게 어떤 의미인가"),
"zh-cn":("跳转到正文","主导航","当前位置","首页","行业动态","伦敦独立戏剧","专栏","Acting UK 编辑部","图片来源","许可证","来源及相关资料","主要来源","更多资料","这对演员意味着什么"),
"ja":("本文へ移動","メインナビゲーション","パンくずリスト","ホーム","業界ニュース","ロンドンのフリンジ演劇","ジャーナル","Acting UK 編集部","画像の出典","ライセンス","出典・関連情報","主な出典","関連情報","俳優にとっての意味"),
"it":("Vai al contenuto","Navigazione principale","Percorso di navigazione","Home","Notizie di settore","Fringe londinese","Magazine","Redazione di Acting UK","Fonte dell’immagine","Licenza","Fonti e approfondimenti","Fonte principale","Approfondimenti","Perché conta per chi recita"),
"uk":("Перейти до основного вмісту","Головне меню","Навігаційний шлях","Головна","Новини індустрії","Незалежний театр Лондона","Журнал","Редакція Acting UK","Джерело зображення","Ліцензія","Джерела й додаткова інформація","Першоджерело","Додаткова інформація","Що це означає для акторів"),
}
KEYS=("Skip to content","Main navigation","Breadcrumb","Home","Industry news","London fringe","Journal","Acting UK editorial","Image source","Licence","Sources and further information","Primary source","Further information","What this means for actors")

def one(s, pattern):
    m=re.search(pattern,s,re.S)
    if not m: raise ValueError(f"Unsupported article structure: {pattern}")
    return m[1]

def extract(source, route):
    if not ROUTE.fullmatch(route): raise ValueError("Not a supported newsroom article URL")
    if f'href="{ORIGIN}{route}"' not in source: raise ValueError("Source route is not canonical")
    block=CONTENT.search(source)
    if not block: raise ValueError("Unsupported newsroom paragraph structure")
    other=TAKEAWAY.search(source)
    figure=re.search(r'<img class="newsroom-lead"\s+[^>]*?\balt="([^"]*)"',source)
    return {"route":route,"source_sha256":sha256(source.encode()).hexdigest(),
      "title":unescape(one(source,r"<h1>([^<]+)</h1>")),
      "description":unescape(one(source,r'<p class="lead">([^<]+)</p>')),
      "category":unescape(one(source,r'<span class="eyebrow">[^<]+ / ([^<]+)</span>')),
      "display_date":unescape(one(source,r'<time datetime="\d{4}-\d{2}-\d{2}">([^<]+)</time>')),
      "image_alt":unescape(figure[1]) if figure else None,
      "takeaway":unescape(other[4]) if other else None,
      "paragraphs":[unescape(v) for v in re.findall(r"<p>([^<]+)</p>",block[2])],
      "links":re.findall(r'<a href="(https://[^"]+)"[^>]*>',source)}

def render(source, route, pack, locale):
    en=extract(source,route)
    if pack.get("schema")!=1 or pack.get("route")!=route or pack.get("source_sha256")!=en["source_sha256"]:
        raise ValueError("Translation does not match the source version")
    if set(pack.get("translations",{}))!=set(LOCALES): raise ValueError("Require one complete reviewed translation per configured language")
    d=pack["translations"][locale]
    expected=("title","description","category","display_date","image_alt","takeaway","paragraphs")
    if set(d)!=set(expected): raise ValueError("Unknown or missing translation fields")
    def safe(x):
        if not isinstance(x,str) or not (1<=len(x.strip())<=4000) or "\x00" in x: raise ValueError("Invalid translation text")
        return escape(x.strip(),quote=True)
    def same_length(e, v): return isinstance(v,list) and len(e)==len(v)
    if not same_length(en["paragraphs"],d["paragraphs"]): raise ValueError("Translation paragraph count differs")
    for k in ("image_alt","takeaway"):
        if (en[k] is None)!=(d[k] is None): raise ValueError(k+" does not match source structure")
    if any(en[k].strip()==d[k].strip() for k in ("title","description") if isinstance(d[k],str)):
        raise ValueError("Untranslated title or description")
    labels=dict(zip(KEYS,FIELDS[locale]))
    section="Industry news" if route.startswith("/news/") else "London fringe"
    labels.update({en["title"]:d["title"],en["description"]:d["description"],
                   en["display_date"]:d["display_date"], section+" / "+en["category"]:labels[section]+" / "+d["category"],
                   "London Fringe":labels["London fringe"]})
    html=CONTENT.sub(lambda m:m[1]+''.join("<p>"+safe(v)+"</p>" for v in d["paragraphs"]),source,count=1)
    if d["takeaway"] is not None: html=TAKEAWAY.sub(lambda m:m[1]+m[2]+m[3]+safe(d["takeaway"])+m[5],html,count=1)
    html=re.sub(r'>([^<>]+)<',lambda m:'>'+safe(labels[unescape(m[1])])+'<' if unescape(m[1]) in labels else m[0],html)
    html=re.sub(r'<title>.*?</title>',lambda _:f'<title>{safe(d["title"])} | Acting UK</title>',html,count=1,flags=re.S)
    attrs={"name:description":d["description"],"property:og:description":d["description"],"property:og:title":d["title"]}
    if d["image_alt"] is not None:
        attrs["property:og:image:alt"]=d["image_alt"]
        html=re.sub(r'(<img class="newsroom-lead"\s+[^>]*?\balt=")([^"]*)(")',lambda m:m[1]+safe(d["image_alt"])+m[3],html,count=1)
    html=re.sub(r'<meta (name|property)="([^"]+)" content="[^"]*">',lambda m:'<meta '+m[1]+'="'+m[2]+'" content="'+safe(attrs[m[1]+":"+m[2]])+'">' if m[1]+":"+m[2] in attrs else m[0],html)
    html=html.replace('<html lang="en-GB">','<html lang="'+LANGS[locale]+'">',1)
    html=re.sub(r'<script\b[^>]*>[\s\S]*?</script>','',html)
    return html

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("route")
    p.add_argument("--source",type=Path,default=Path.cwd())
    a=p.parse_args()
    if not ROUTE.fullmatch(a.route): p.error("Need a normal canonical newsroom route")
    src=(a.source/a.route[1:]).read_text(encoding="utf-8")
    print(json.dumps(extract(src,a.route),ensure_ascii=False,indent=2))
