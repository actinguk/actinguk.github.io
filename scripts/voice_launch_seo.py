"""Small, source-preserving SEO polish for the built voice cluster."""
from __future__ import annotations
import argparse
from html import escape, unescape
import re
from pathlib import Path
from voice_sitemap import BASE, LANGS, ROUTES, pages, prefix, Page, canonical, filename, LABELS

def heading(raw):
    hits=re.findall(r'<h1\b[^>]*>(.*?)</h1>',raw,flags=re.S|re.I)
    if len(hits)!=1 or '<' in hits[0]:
        raise ValueError("Expected a single plain-text H1")
    return unescape(hits[0]).strip()

def plan(site):
    groups=pages(Path(site))
    routes=ROUTES[1:]
    title={}
    for route in routes:
        for locale,(_,raw,_) in groups[route].items():
            title[locale,route]=heading(raw)
    outputs={}
    for locale,(path,raw,parsed) in groups[ROUTES[0]].items():
        wanted=parsed.meta['og:title']
        if not wanted: raise ValueError("Hub missing localized og:title")
        if len(re.findall(r'<h1\b',raw,flags=re.I))!=1:
            raise ValueError("Expected a single hub H1")
        out,n=re.subn(r'(<h1\b[^>]*>)[^<]*(<span>\.</span>)?(</h1>)',
                       lambda m:m[1]+escape(wanted)+(m[2] or "")+m[3],raw,count=1,flags=re.S|re.I)
        if n!=1:raise ValueError("Hub missing H1")
        photo=groups[routes[0]].get(locale)
        if photo and not parsed.meta.get("og:image"):
            _,_,article=photo
            image=article.meta.get("og:image","")
            alt=article.meta.get("og:image:alt","")
            if not image.startswith(BASE+"/assets/voice-editorial/") or not alt:
                raise ValueError("Missing existing approved recording photograph metadata")
            if out.count("</head>")!=1:raise ValueError("Hub malformed head")
            tags=f'<meta property="og:image" content="{escape(image,quote=True)}">\n<meta property="og:image:alt" content="{escape(alt,quote=True)}">\n'
            out=out.replace("</head>",tags+"</head>",1)
        outputs[path]=out
    for route in routes:
        for locale,(path,raw,parsed) in groups[route].items():
            if 'data-voice-related="true"' in raw:
                outputs[path]=raw
                continue
            # Existing aside has a visible localized "Explore more" heading.
            # Link only to actual indexable siblings in the same locale.
            links=[]
            for other in routes:
                if other!=route and (locale,other) in title:
                    href=prefix(locale)+other
                    if href not in parsed.links:
                        links.append(f'<a href="{escape(href,quote=True)}">{escape(title[locale,other])}</a>')
            if not links:
                outputs[path]=raw
                continue
            marker='<div data-voice-related="true">'+''.join(links)+'</div>'
            out,n=re.subn(r'(<aside class="side">.*?)(</aside>)',lambda m:m[1]+marker+m[2],raw,count=1,flags=re.S)
            if n!=1:raise ValueError("Missing article sidebar")
            outputs[path]=out
    add_legacy_context(site, groups, title, outputs)
    return outputs

def add_legacy_context(site, groups, title, outputs):
    # Existing November voice pieces already in the crawl graph.
    mapping=(
        ("/news/voice-acting-microphone-distance-performance.html", ROUTES[0]+"#craft"),
        ("/news/ai-voice-consent-actors-contracts.html", ROUTES[3]),
    )
    for locale in LANGS:
        for old_route,destination in mapping:
            path=filename(Path(site),locale,old_route)
            target=destination.split("#")[0]
            if not path.is_file() or locale not in groups[target]: continue
            raw=path.read_text(encoding="utf-8")
            p=Page(raw)
            if p.held: continue
            canonical(p,locale,old_route)
            href=prefix(locale)+destination
            if href in p.links:
                outputs[path]=raw
                continue
            label=LABELS[locale][3] if target==ROUTES[0] else title[locale,target]
            link='<p class="voice-contextual-link"><a href="'+escape(href,quote=True)+'">'+escape(label)+'</a></p>'
            out,n=re.subn(r'(<p\b[^>]*\bclass="lead"[^>]*>.*?</p>)',lambda m:m[1]+link,raw,count=1,flags=re.S)
            if n!=1: raise ValueError("Missing reviewed lead on "+str(path))
            outputs[path]=out

def apply(site):
    updates=plan(site)
    for path,output in updates.items():
        if path.read_text(encoding="utf-8")!=output:
            path.write_text(output,encoding="utf-8")
    print(f"Voice launch SEO: validated {len(updates)} pages.")
    return len(updates)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--site",type=Path,required=True)
    a=p.parse_args()
    apply(a.site)

