"""Keep internal editorial navigation in the selected language."""
from html import escape, unescape
import re
from urllib.parse import urlencode, urljoin, urlsplit, urlunsplit

ORIGIN="https://actinguk.com"
NATIVE={
"de":("Acting UK auf Deutsch","Hier findest du die Seiten, die auf Deutsch verfügbar sind.","Diese Seite gibt es noch nicht auf Deutsch.","Du kannst das englische Original lesen oder auf Deutsch weiterstöbern.","Englisches Original öffnen","Zur deutschen Ausgabe"),
"fr":("Acting UK en français","Retrouvez ici les guides et articles déjà disponibles en français.","Cette page n’est pas encore disponible en français.","Vous pouvez lire la version originale en anglais ou parcourir l’édition française.","Lire la version anglaise","Revenir à l’édition française"),
"es":("Acting UK en español","Aquí encontrarás las páginas que ya están disponibles en español.","Esta página todavía no está disponible en español.","Puedes leer el original en inglés o seguir explorando la edición en español.","Leer el original en inglés","Volver a la edición en español"),
"ko":("Acting UK 한국어판","아래에서 한국어로 읽을 수 있는 기사와 가이드를 찾아보세요.","아직 한국어 번역이 없습니다.","이 페이지의 영어 원문을 읽거나 한국어판에서 다른 글을 볼 수 있습니다.","이 페이지를 영어로 읽기","한국어판 홈으로 돌아가기"),
"zh-cn":("Acting UK 简体中文版","在这里浏览已经翻译成简体中文的报道和指南。","此页面暂无简体中文版","你可以阅读英文原文，也可以返回简体中文版继续浏览。","阅读英文原文","返回简体中文版"),
"ja":("Acting UK 日本語版","日本語で読める記事とガイドをまとめています。","このページはまだ日本語に翻訳されていません。","英語の原文を読むか、日本語版に戻ってほかの記事をご覧ください。","英語の原文を読む","日本語版トップへ"),
"it":("Acting UK in italiano","Qui trovi gli articoli e le guide già disponibili in italiano.","Questa pagina non è ancora disponibile in italiano.","Puoi leggere l’originale in inglese oppure continuare a esplorare l’edizione italiana.","Leggi l’originale in inglese","Torna all’edizione italiana"),
"uk":("Acting UK українською","Тут зібрано статті й путівники, доступні українською.","Українського перекладу ще немає","Ви можете прочитати англійський оригінал або переглянути інші матеріали українською.","Прочитати цю сторінку англійською","Повернутися до української версії")
}
LOCAL = re.compile(r"^/(?:de|fr|es|ko|zh-cn|ja|it|uk)(?:/|$)")
ANCHOR = re.compile(r'<a\b[^>]*>',re.I)
HREF = re.compile(r'''(?<![\w-])href\s*=\s*(["'])(.*?)\1''',re.I|re.S)
EDITION_ASSET = re.compile(r"\.(?:pdf|ics|zip|xml|json|png|webp|jpg|jpeg|svg|gif|mp3|mp4|css|js|ico|woff2?)$",re.I)
ALIASES = {"/journal/first-headshots.html":"/journal/acting-headshots-london.html"}

def localized_destination(raw, base_route, locale, routes):
    if locale=="en" or not raw or raw.startswith("#") or any(ord(c)<32 for c in raw) or "\\" in raw:
        return raw
    try:
        u=urlsplit(urljoin(ORIGIN+base_route,raw))
        if u.scheme not in {"http","https"} or u.netloc.lower() not in {"actinguk.com","www.actinguk.com","actinguk.github.io"}:
            return raw
    except ValueError:
        return raw
    path=u.path or "/"
    if LOCAL.match(path) or path.rstrip("/") in {"/statistics","/admin","/api"} or path.startswith(("/statistics/","/admin/","/api/")):
        return raw
    if path.startswith("/assets/") or EDITION_ASSET.search(path):
        return urlunsplit(("","",path,u.query,u.fragment))
    if not re.fullmatch(r"/[a-zA-Z0-9/_.-]*",path) or "//" in path:
        return raw
    if path.endswith("/index.html"): path=path[:-10]
    path=ALIASES.get(path,path)
    if path+"/" in routes: path=path+"/"
    if path=="/" or path in routes:
        return urlunsplit(("","","/"+locale+path,u.query,u.fragment))
    original=urlunsplit(("","",path,u.query,u.fragment))
    return "/"+locale+"/available/?"+urlencode({"page":original})

def localize_anchors(html, base_route, locale, routes):
    def change(m):
        h=HREF.search(m[0])
        try:
            u=urlsplit(urljoin(ORIGIN+base_route,unescape(h[2]))) if h else None
            is_privacy=bool(u and u.netloc.lower() in {"actinguk.com","www.actinguk.com","actinguk.github.io"}
              and u.path.rstrip("/")=="/privacy" and "data-au-privacy" not in m[0])
        except ValueError:
            is_privacy=False
        tag=HREF.sub(lambda h:'href='+h[1]+escape(localized_destination(unescape(h[2]),base_route,locale,routes),quote=True)+h[1], m[0],count=1)
        return tag[:-1]+" data-au-privacy>" if is_privacy else tag
    return ANCHOR.sub(change,html)

def avail_page(locale, lang, routes, names, unavailable=False, original="/"):
    home,lead,missing,message,english,back=NATIVE[locale]
    title=missing if unavailable else home
    list_html="".join(f'<li><a href="/{locale}{route}">{escape(names[route])}</a></li>' for route in sorted(routes))
    links=f'<p><a href="{escape(original,quote=True)}" data-reading-original data-reading-path="{escape(original,quote=True)}" aria-label="{escape(english)}">{escape(english)}</a></p>' if unavailable else ""
    more=f'<p><a href="/{locale}/">{escape(back)}</a></p>' if unavailable else f'<ul>{list_html}</ul>'
    body=f'<main class="wrap" id="main"><article><div class="hero"><h1>{escape(title)}</h1><p class="lead">{escape(message if unavailable else lead)}</p></div><div class="layout"><div class="content">{links}{more}</div></div></article></main>'
    head=f'<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,follow"><title>{escape(title)} | Acting UK</title><link rel="stylesheet" href="/assets/article.css">'
    nav=f'<header><div class="wrap nav"><a class="logo" href="/{locale}/">Acting<span> UK</span></a><nav class="navlinks"><a href="/{locale}/">{escape(home)}</a></nav></div></header>'
    return f'<!doctype html>\n<html lang="{lang}"><head>{head}</head><body>{nav}{body}<footer class="wrap"><p>© Acting UK</p></footer></body></html>\n'
