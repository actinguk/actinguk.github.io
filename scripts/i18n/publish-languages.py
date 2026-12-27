"""Build reviewed public translations and add a small, additive language control."""
import argparse
import hashlib
from html import escape, unescape
import json
from pathlib import Path
import re
import shutil
import subprocess

from inventory import ORIGIN, inventory
from article_locale import render as render_article
from language_navigation import localized_destination, localize_anchors, avail_page
from static_locale import render as render_static
from archive_locale import ARCHIVE_ROUTES, render as render_archive
from privacy_locale import ROUTE as PRIVACY_ROUTE, ASSET as PRIVACY_ASSET, checked_copy as privacy_copy, apply_display as apply_privacy_display
from legacy_essay_locale import APPROVED as LEGACY_ESSAYS, validate_essay, clean_locale as clean_essay_locale
from jobs_locale import render as render_jobs
from fringe_calendar_locale import ROUTE as FRINGE_CALENDAR_ROUTE, render as render_fringe_calendar
from home_locale import render as render_home
from coaches_locale import ROUTE as COACHES_ROUTE, render as render_coaches
from journal_locale import ROUTE as JOURNAL_ROUTE, render as render_journal

HERE = Path(__file__).resolve().parent
LOCALES = json.loads((HERE / "locales.json").read_text())
ABOUT = json.loads((HERE / "about.json").read_text())
PATHS = {"/about/": "about/index.html", "/guides/actor-calendar/2026-12-10.html": "guides/actor-calendar/2026-12-10.html"}
APPROVED = {
    "/about/": "27081b3df2e4be46300db0de4fad8c9d7e97b0447cfc3342e02ff4f3bf46f4b8",
    "/guides/actor-calendar/2026-12-10.html": "5c6ec2a9cdd7ab7574065f59cae0cac825660732b93fec71ff3cec2f9a705b11",
}
CODES = {"en":"EN","de":"DE","fr":"FR","es":"ES","ko":"KO","zh-cn":"中文","ja":"日本語","it":"IT","uk":"УКР"}
LANGUAGE = {"en":{"label":"English","lang":"en-GB","language":"Language"},**LOCALES}
FALLBACK = {"en":"This page is in English. See what’s available in another language:",
    "de":"Diese Seite ist noch nicht in der ausgewählten Sprache verfügbar.",
    "fr":"Cette page n’est pas encore disponible dans la langue choisie.",
    "es":"Esta página aún no está disponible en el idioma elegido.",
    "ko":"이 페이지는 아직 선택한 언어로 제공되지 않습니다.",
    "zh-cn":"此页面尚未提供所选语言的版本。",
    "ja":"このページは選択した言語ではまだ公開されていません。",
    "it":"Questa pagina non è ancora disponibile nella lingua scelta.","uk":"Ця сторінка ще не перекладена вибраною мовою."}
HEADER = re.compile(r'<header\b[^>]*>.*?</header>',re.I|re.S)
CSS = '<link rel="stylesheet" href="/assets/language-chip.css?v=underline-sdr-1">'
JS = '<script src="/assets/language-chip.js?v=editions-1" defer></script>'
ABOUT_EN = (
    "Acting UK brings together practical career guidance, training, casting and representation resources for actors at different stages. The directory is selective and is not an official accreditation or ranking.",
    "Our articles are editorial resources, not advice from a casting director, lawyer or immigration adviser unless explicitly attributed to a qualified contributor.",
)
def translated_path(locale, route):
    return route if locale == "en" else "/" + locale + route

def about_page(source, locale):
    d = ABOUT[locale]; t = LOCALES[locale]
    mapped = {
        "About Acting UK":d["title"],"Independent editorial resource":d["kicker"],
        "An independent, free-to-browse editorial guide for actors in the British acting industry.":d["lead"],
        "Why Acting UK exists":d["h1"],ABOUT_EN[0]:d["p1"],"Our editorial approach":d["h2"],ABOUT_EN[1]:d["p2"],"Our standards":d["h3"],
        "Keep exploring":d["more"],"Acting UK resources":d["resources"],"Full resource directory":d["full"],
        "Career guides":d["careers"],"The Actor’s Journal":d["journal"],"How we research our guides":d["research"],
        "Home":t["home"],**({"Skip to content":"Перейти до основного вмісту"} if locale=="uk" else {}),"Training":d["training"],"Agents":d["agents"],"Casting":t["casting"],
        "Coaches":d["coaches"],"Guides":t["guide"],"Journal":d["journal"],"About":d["about"],"Editorial policy":d["policy"],
        "Directory methodology":d["method"],"Contact":d["contact"],"Privacy":t["privacy"],"Independent guidance for UK actors.":d["footer"],
    }
    if locale in ("zh-cn","ja","ko"):
        separator,final = ("、","和") if locale=="zh-cn" else ("、","、") if locale=="ja" else (", ",", ")
    else:
        separator,final=", ", {"de":" und ","fr":", ainsi que ","es":" y ","it":" e ","uk":" та "}[locale]
    links = [f'<a href="{path}">{escape(d[k])}</a>' for path,k in (
        ("/editorial-policy/","policyLink"),("/directory-methodology/","methodLink"),("/authors/","authorLink"))]
    tight=locale in ("ja","ko")
    cn=locale=="zh-cn"
    para = "<p>" + (escape(d["pre"])+(" " if d["pre"] and not cn else "")) + links[0]+separator+links[1]+final+links[2]+("" if tight else "。" if cn else ". ")+escape(d["p3"])+"</p>"
    out, n = re.subn(r"<p>Read our <a .*?</p>",lambda _:para,source,count=1,flags=re.S)
    if n != 1: raise ValueError("About editorial links changed")
    out = re.sub(r'>([^<>]+)<',lambda m: ">"+escape(mapped.get(m[1],m[1]))+"<" if m[1] in mapped else m[0],out)
    out = out.replace("ACTING UK / Independent editorial resource","ACTING UK / "+escape(d["kicker"]))
    out = re.sub(r'<title>.*?</title>',lambda _:f'<title>{escape(d["title"])} | Acting UK</title>',out,flags=re.S,count=1)
    out = re.sub(r'<meta name="description" content="[^"]*">',lambda _:f'<meta name="description" content="{escape(d["lead"])}">',out,count=1)
    for name,value in [("og:title",d["title"]),("og:description",d["lead"])]:
        out=re.sub(f'<meta property="{name}" content="[^"]*">',lambda _:f'<meta property="{name}" content="{escape(value)}">',out,count=1)
    out = re.sub(r'(<html lang=")[^"]+(")',lambda m:m[1]+t["lang"]+m[2],out,count=1)
    if locale=="uk":
        for en,tr in (("Main navigation","Головне меню"),("Breadcrumb","Навігаційний шлях")):
            out=out.replace(f'aria-label="{en}"',f'aria-label="{tr}"')
    return re.sub(r'<script type="application/ld\+json">.*?</script>','',out,flags=re.S)

def alternate(routes, route, availability=None):
    if route not in routes: return ""
    ready=set(LANGUAGE) if availability is None else {"en", *availability.get(route,())}
    versions = [("x-default",route),*((v["lang"],translated_path(k,route)) for k,v in LANGUAGE.items() if k in ready)]
    return "".join(f'<link rel="alternate" hreflang="{lang}" href="{ORIGIN}{path}">' for lang,path in versions)

def chip(route, locale, routes, canonical=None):
    same=route in routes
    note=""
    rows=[]
    for key,meta in LANGUAGE.items():
        current=key==locale
        label=escape(meta["label"])+(' <span aria-hidden="true">✓</span>' if current else "")
        if route=="/available/":
            dest="/" if key=="en" else f"/{key}/available/"
        else:
            dest=route if key=="en" else localized_destination(route,route,key,canonical or routes)
        item=f'<a lang="{meta["lang"]}" href="{dest}"'+(' aria-current="page"' if current else '')+'>'+label+'</a>' if dest else f'<span lang="{meta["lang"]}">{label}</span>'
        rows.append("<li>"+item+"</li>")
    m=LANGUAGE[locale]
    return '<details class="language-chip"><summary aria-label="'+escape(m["language"]+": "+m["label"])+'">'+'<span class="language-chip-label">'+CODES[locale]+'</span><span aria-hidden="true"> ▾</span></summary><ul>'+note+''.join(rows)+'</ul></details>'

def add_control(source, route, locale, routes, canonical=None, is_notice=False, availability=None):
    if 'class="language-chip"' in source: raise ValueError(f"{route}: language control already present")
    if is_notice and route == "/casting-opportunities/" and locale != "en":
        # The downstream Jobs renderer must not treat a translation notice as a board.
        source = re.sub(r'<html\b[^>]*>', lambda m: m[0][:-1] + ' data-au-jobs-unavailable="true">', source, count=1)
    control=chip(route,locale,routes,canonical)
    if locale!="en":
        choices=sorted(canonical or routes)
        # Only the shared navbar needs this map; ordinary edition links are rewritten server-side.
        # Every hardcoded masthead path is verified before use.
        top=("/","/guides/actor-calendar/","/training/","/agents/","/casting/","/casting-opportunities/","/voice-acting-jobs/","/coaches.html","/guides/","/journal.html","/news/","/london-fringe-theatre/","/privacy/")
        data={path:localized_destination(path,route,locale,choices) for path in top}
        names=LOCALES[locale]
        names_about=ABOUT[locale]
        labels={"Calendar":names["calendar"],"Training":names_about["training"],"Agents":names_about["agents"],
          "Casting":names["casting"],"Jobs":names["jobs"],"Voice acting":names["voice"],"Coaches":names_about["coaches"],
          "Guides":names["guide"],"Journal":names_about["journal"],"News":names["news"],"London Fringe":names["theatre"]}
        payload=escape(json.dumps({"routes":data,"labels":labels},ensure_ascii=False),quote=True)
        source=re.sub(r'<html\b[^>]*>',lambda m:m[0][:-1]+' data-au-edition="'+payload+'">',source,1,flags=re.I)
    head=HEADER.search(source)
    if not head:
        # Rare canonical templates without a masthead still get a usable control.
        out,n=re.subn(r'(<body\b[^>]*>)',lambda m:m[1]+'<div class="language-chip-standalone">'+control+'</div>',source,1,flags=re.I)
        if n!=1: raise ValueError(f"{route}: cannot find page body")
    else:
        mark=head[0].find('<button class="mobile"')
        if mark<0: mark=head[0].lower().rfind("</div>")
        if mark<0: mark=head[0].lower().rfind("</header>")
        out=source[:head.start()+mark]+control+source[head.start()+mark:]
    if "</head>" not in out: raise ValueError(f"{route}: no closing head")
    return out.replace("</head>",CSS+JS+("" if is_notice else alternate(routes,route,availability))+"</head>",1)

def prepare_locale(raw, route, locale, source, prebuilt=None):
    if prebuilt is not None:
        html=prebuilt
    elif route=="/about/":
        html=about_page(raw,locale)
    else:
        html=subprocess.check_output(["node",str(HERE/"render-briefing.mjs"),str(source/PATHS[route]),locale],text=True)
        html=re.sub(r'<nav class="crumb"[^>]*data-language-picker[^>]*>.*?</nav>','',html,1,flags=re.S)
    html=re.sub(r'<meta name="robots"[^>]*>|<link rel="canonical"[^>]*>|<meta property="og:url"[^>]*>','',html)
    html=re.sub(r'<script\b[^>]*src="/assets/analytics\.js"[^>]*>\s*</script>','',html)
    # Existing relative public links still resolve to their English originals.
    # Root-relative paths need no rewriting; hash links stay on the current page.
    dest=ORIGIN+translated_path(locale,route)
    html=html.replace("</head>",f'<link rel="canonical" href="{dest}"><meta property="og:url" content="{dest}"><meta name="robots" content="index,follow"></head>',1)
    return html

def apply(site, source):
    inv=inventory(site)
    if not inv["entries"]: raise ValueError("No canonical English public pages")
    rows={r["route"]:r["file"] for r in inv["entries"]}
    routes=set()
    for route,file in PATHS.items():
        if route in rows and hashlib.sha256((source/file).read_bytes()).hexdigest()==APPROVED[route]:
            routes.add(route)
        else:
            print(f"Not publishing stale or unavailable translation: {route}",flush=True)
    article_pages={}
    privacy_labels={}
    for pack_file in sorted((HERE/"reviewed").glob("*.json")):
        try:
            if pack_file.is_symlink() or pack_file.stat().st_size>500000:
                raise ValueError("unexpected translation pack file")
            pack=json.loads(pack_file.read_text(encoding="utf-8"))
            route=pack["route"]
            if route not in rows or route in routes or route==FRINGE_CALENDAR_ROUTE:
                raise ValueError("noncanonical or duplicate route")
            raw=(source/rows[route]).read_text(encoding="utf-8")
            ready={locale:render_article(raw,route,pack,locale) for locale in LOCALES}
            article_pages[route]=ready
            routes.add(route)
        except (OSError,ValueError,TypeError,AttributeError,KeyError) as err:
            print(f"Translation held: {pack_file.name}: {err}",flush=True)
    # Ready locales are tracked per original route. An unreviewed or stale pack
    # never gets hreflang, an indexable page, or counted as a finished translation.
    availability={route:set(LOCALES) for route in routes}
    for folder, kind in (("static-reviewed","static"),("jobs-reviewed","jobs")):
        for file in sorted((HERE/folder).glob("*.json")):
            try:
                if file.is_symlink() or file.stat().st_size>500000:
                    raise ValueError("unexpected translation pack file")
                pack=json.loads(file.read_text(encoding="utf-8"))
                route,locale=pack["route"],pack["locale"]
                if route not in rows or route==FRINGE_CALENDAR_ROUTE or locale not in LOCALES or locale in availability.get(route,set()) or pack.get("reviewed") is not True:
                    raise ValueError("unreviewed, duplicate or noncanonical route")
                raw=(source/rows[route]).read_text(encoding="utf-8")
                legacy_essay=kind=="static" and route in LEGACY_ESSAYS
                if legacy_essay:
                    validate_essay(raw,route,source)
                else:
                    scripts=re.findall(r'<script\b([^>]*)>',raw,re.I)
                    if any(not (re.search(r'\btype="application/ld\+json"',m) or re.search(r'\bsrc="/assets/analytics\.js"',m)) for m in scripts):
                        raise ValueError("dynamic markup requires a dedicated localization adapter")
                if kind=="jobs":
                    ready=render_jobs(raw,pack)
                else:
                    ready=render_static(raw,pack,LOCALES[locale]["lang"])
                if route == PRIVACY_ROUTE:
                    if kind != "static":
                        raise ValueError("privacy requires a reviewed static pack")
                ready=clean_essay_locale(ready,route) if legacy_essay else re.sub(r'<script\b[^>]*>[\s\S]*?</script>','',ready)
                if route == PRIVACY_ROUTE:
                    copy=privacy_copy(source,raw,locale)
                    prepared=prepare_locale(raw,route,locale,source,prebuilt=ready)
                    apply_privacy_display(localize_anchors(prepared,route,locale,set(rows)),locale,copy)
                    privacy_labels[locale]=copy
                article_pages.setdefault(route,{})[locale]=ready
                availability.setdefault(route,set()).add(locale)
                routes.add(route)
            except (OSError,ValueError,TypeError,AttributeError,KeyError) as err:
                print(f"Translation held: {file.name}: {err}",flush=True)
    # The calendar owns its structured source plus a known, isolated filter script.
    # A missing, stale or malformed pack remains a noindex availability notice.
    for pack_path in sorted((HERE/"calendar-reviewed").glob("*.json")):
        route="/guides/actor-calendar/"
        try:
            if pack_path.is_symlink() or pack_path.stat().st_size>500000:
                raise ValueError("unexpected calendar translation pack")
            pack=json.loads(pack_path.read_text(encoding="utf-8"))
            locale=pack["locale"]
            if route not in rows or locale not in LOCALES or pack["route"]!=route or pack.get("reviewed") is not True or locale in availability.get(route,set()):
                raise ValueError("unreviewed, duplicate or noncanonical calendar pack")
            ready=subprocess.check_output([
                "node", str(HERE/"calendar-index-locale.mjs"), "render",
                str(source/rows[route]), str(source/"content/actor-calendar.json"),
                str(pack_path)
            ], text=True, stderr=subprocess.PIPE, timeout=30)
            article_pages.setdefault(route,{})[locale]=ready
            availability.setdefault(route,set()).add(locale)
            routes.add(route)
        except subprocess.CalledProcessError as err:
            reason=re.search(r"(?:^|\n)Error: ([^\n]+)",err.stderr or "")
            print(f"Translation held: {pack_path.name}: {reason[1] if reason else err}",flush=True)
        except (OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired) as err:
            print(f"Translation held: {pack_path.name}: {err}",flush=True)
    # The coach directory has an isolated, review-locked filter. Profile links
    # remain in the reader's locale, even where the normal availability notice is needed.
    for file in sorted((HERE/"coaches-reviewed").glob("*.json")):
        try:
            if file.is_symlink() or file.stat().st_size>500000:
                raise ValueError("unexpected coach translation pack file")
            pack=json.loads(file.read_text(encoding="utf-8"))
            locale=pack["locale"]
            if COACHES_ROUTE not in rows or locale not in LOCALES or locale in availability.get(COACHES_ROUTE,set()):
                raise ValueError("duplicate or noncanonical coach translation pack")
            ready=render_coaches((source/rows[COACHES_ROUTE]).read_text(encoding="utf-8"),
                (source/"assets/coaches.js").read_text(encoding="utf-8"), pack, LOCALES[locale]["lang"])
            article_pages.setdefault(COACHES_ROUTE,{})[locale]=ready
            availability.setdefault(COACHES_ROUTE,set()).add(locale)
            routes.add(COACHES_ROUTE)
        except (OSError,ValueError,TypeError,AttributeError,KeyError) as err:
            print(f"Coach translation held: {file.name}: {err}",flush=True)
    # The journal keeps a localized count/filter and routes its card links
    # through the usual true-edition or noindex availability navigation.
    for file in sorted((HERE/"journal-reviewed").glob("*.json")):
        try:
            if file.is_symlink() or file.stat().st_size > 500000:
                raise ValueError("unexpected journal translation pack")
            pack=json.loads(file.read_text(encoding="utf-8"))
            locale=pack["locale"]
            if JOURNAL_ROUTE not in rows or locale not in LOCALES or locale in availability.get(JOURNAL_ROUTE,set()):
                raise ValueError("duplicate or noncanonical journal translation pack")
            ready=render_journal((source/rows[JOURNAL_ROUTE]).read_text(encoding="utf-8"),
                (source/"assets/journal.js").read_text(encoding="utf-8"), pack, LOCALES[locale]["lang"])
            article_pages.setdefault(JOURNAL_ROUTE,{})[locale]=ready
            availability.setdefault(JOURNAL_ROUTE,set()).add(locale)
            routes.add(JOURNAL_ROUTE)
        except (OSError, ValueError, TypeError, AttributeError, KeyError) as err:
            print(f"Journal translation held: {file.name}: {err}",flush=True)
    # This rolling schedule is not a static pack or the UK Actor Calendar.
    # Card metadata comes only from article locale HTML which passed the exact-source
    # validators above, never from ad hoc translated index excerpts.
    fringe_packs=sorted((HERE/"fringe-calendar-reviewed").glob("*.json"))
    if FRINGE_CALENDAR_ROUTE in rows and fringe_packs:
        try:
            data=subprocess.check_output([
                "node",str(HERE/"fringe-schedule-data.mjs"),str(source/"news/editorial-index.json")
            ],text=True,stderr=subprocess.PIPE,timeout=30)
            model=json.loads(data)
        except (OSError,ValueError,subprocess.SubprocessError) as err:
            print(f"Fringe calendar translations held: {err}",flush=True)
            model=None
        if model is not None:
            for file in fringe_packs:
                try:
                    if file.is_symlink() or file.stat().st_size>50000:
                        raise ValueError("unexpected Fringe calendar translation pack")
                    pack=json.loads(file.read_text(encoding="utf-8"))
                    locale=pack["locale"]
                    if locale not in LOCALES or locale in availability.get(FRINGE_CALENDAR_ROUTE,set()):
                        raise ValueError("duplicate or noncanonical Fringe calendar pack")
                    ready_articles={route:translations[locale] for route,translations in article_pages.items()
                       if route.startswith("/london-fringe-theatre/") and locale in translations}
                    ready=render_fringe_calendar(model,pack,locale,LOCALES[locale]["lang"],ready_articles)
                    article_pages.setdefault(FRINGE_CALENDAR_ROUTE,{})[locale]=ready
                    availability.setdefault(FRINGE_CALENDAR_ROUTE,set()).add(locale)
                    routes.add(FRINGE_CALENDAR_ROUTE)
                except (OSError,ValueError,TypeError,AttributeError,KeyError) as err:
                    print(f"Fringe calendar translation held: {file.name}: {err}",flush=True)
    # Archive equivalence depends on every current card, not just translated chrome.
    archive_data=None
    archive_files=sorted((HERE/"archive-reviewed").glob("archive-*.json"))
    for file in archive_files:
        try:
            if file.is_symlink() or file.stat().st_size>500000:
                raise ValueError("unexpected archive pack file")
            pack=json.loads(file.read_text(encoding="utf-8"))
            route,locale=pack["route"],pack["locale"]
            if route not in ARCHIVE_ROUTES or route not in rows or locale not in LOCALES or locale in availability.get(route,set()):
                raise ValueError("duplicate or noncanonical archive pack")
            if archive_data is None:
                entries=json.loads((source/"news/editorial-index.json").read_text(encoding="utf-8"))["articles"]
                index={r["url"]:r for r in entries}
                if len(index)!=len(entries):
                    raise ValueError("duplicate canonical archive article")
                pins=json.loads((HERE/"archive-card-metadata-pins.json").read_text(encoding="utf-8"))
                archive_data=(index,pins)
            index,pins=archive_data
            categories=json.loads((HERE/f"archive-categories.{locale}.json").read_text(encoding="utf-8"))
            current=(source/rows[route]).read_text(encoding="utf-8")
            ready=render_archive(current,route,locale,pack,categories,index,article_pages,
                lambda k:(source/rows[k]).read_text(encoding="utf-8"),pins,LOCALES[locale]["lang"])
            article_pages.setdefault(route,{})[locale]=ready
            availability.setdefault(route,set()).add(locale)
            routes.add(route)
        except (OSError,ValueError,TypeError,AttributeError,KeyError) as err:
            print(f"Archive translation held: {file.name}: {err}",flush=True)
    updates={}
    # The homepage edition is edited during assembly; never evaluate its raw, pre-newsroom source.
    home_path=site/rows["/"] if "/" in rows else None
    if home_path is not None:
        for pack_file in sorted((HERE/"home-reviewed").glob("*.json")):
            try:
                if pack_file.is_symlink() or pack_file.stat().st_size>500000:
                    raise ValueError("unexpected homepage pack file")
                pack=json.loads(pack_file.read_text(encoding="utf-8"))
                locale=pack["locale"]
                if pack.get("route")!="/" or locale not in LOCALES or locale in availability.get("/",set()):
                    raise ValueError("noncanonical or duplicate homepage pack")
                homepage,asset,bundle,ready=render_home(
                    home_path.read_text(encoding="utf-8"),(source/"assets/index.js").read_text(encoding="utf-8"),pack,locale,set(rows))
                if not ready:
                    raise ValueError("no fully reviewed current or previous localized edition")
                article_pages.setdefault("/",{})[locale]=homepage
                availability.setdefault("/",set()).add(locale)
                routes.add("/")
                updates[site/asset]=bundle
            except (OSError,ValueError,TypeError,AttributeError,KeyError) as err:
                print(f"Homepage translation held: {pack_file.name}: {err}",flush=True)
    for route, file in rows.items():
        p=site/file
        updates[p]=add_control(p.read_text(encoding="utf-8"),route,"en",routes,set(rows),availability=availability)
    names={k:{} for k in LOCALES}
    for route in sorted(routes):
        file=rows[route]
        raw=(source/file).read_text(encoding="utf-8")
        for locale in sorted(availability[route]):
            path=site/locale/file
            ready=article_pages.get(route,{}).get(locale)
            page=prepare_locale(raw,route,locale,source,prebuilt=ready)
            title=re.search(r"<h1>([^<]+)</h1>",page,re.S)
            names[locale][route]=unescape(title[1]) if title else route
            page=localize_anchors(page,route,locale,set(rows))
            if route == PRIVACY_ROUTE:
                page=apply_privacy_display(page,locale,privacy_labels[locale])
            updates[path]=add_control(page,route,locale,routes,set(rows),availability=availability)
    for locale, info in LOCALES.items():
        ready_routes=set(names[locale])
        if "/" not in ready_routes:
            index=avail_page(locale,info["lang"],ready_routes,names[locale])
            updates[site/locale/"index.html"]=add_control(index,"/",locale,routes,set(rows),is_notice=True)
        missing=avail_page(locale,info["lang"],ready_routes-{"/"},names[locale],unavailable=True)
        updates[site/locale/"available/index.html"]=add_control(missing,"/available/",locale,routes,set(rows),is_notice=True)
        for route,file in rows.items():
            if route=="/" or route in ready_routes:
                continue
            page=avail_page(locale,info["lang"],ready_routes,names[locale],unavailable=True,original=route)
            updates[site/locale/file]=add_control(page,route,locale,routes,set(rows),is_notice=True)
    for path,html in updates.items():
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(html,encoding="utf-8")
    for name in ("language-chip.css","language-chip.js","actor-calendar-locale.js","coaches-locale.js","coaches-locale.css"):
        shutil.copyfile(HERE/name,site/"assets"/name)
    if privacy_labels:
        shutil.copyfile(HERE/PRIVACY_ASSET,site/"assets"/PRIVACY_ASSET)
    if any(route in routes for route in ARCHIVE_ROUTES):
        name="editorial-archive-locale.js"
        shutil.copyfile(HERE/name,site/"assets"/name)
    print(f"Added language control to {len(rows)} English pages; published {sum(len(v) for v in availability.values())} approved translations.")
    return routes

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--site",type=Path,required=True)
    p.add_argument("--source",type=Path,required=True)
    args=p.parse_args()
    apply(args.site.resolve(),args.source.resolve())

