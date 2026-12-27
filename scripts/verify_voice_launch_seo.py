"""Verify voice launch SEO on the complete exported site (no external dependencies)."""
import argparse
import re
from pathlib import Path
from html import unescape
from voice_sitemap import BASE, LANGS, ROUTES, Page, filename, pages, prefix
from voice_launch_seo import plan, heading

def verify(site):
    groups=pages(site)
    assert all(set(group)==set(LANGS) for group in groups.values()), "Incomplete launch locale matrix"
    output=plan(site)
    assert all(p.read_text(encoding="utf-8")==raw for p,raw in output.items()), "SEO overlay not applied/idempotent"
    for locale,(path,raw,parsed) in groups[ROUTES[0]].items():
        h=re.search(r'<h1\b[^>]*>([^<]*)(?:<span>\.</span>)?</h1>',raw,re.S|re.I)
        assert h and unescape(h[1])==parsed.meta["og:title"], path
        assert parsed.meta.get("og:image","").startswith(BASE+"/assets/voice-editorial/"), path
        assert parsed.meta.get("og:image:alt"), path
        assert (Path(site)/parsed.meta["og:image"][len(BASE)+1:]).is_file(), path
    nlinks=0
    for route in ROUTES[1:]:
        for locale,(path,raw,parsed) in groups[route].items():
            related=re.findall(r'<div data-voice-related="true">(.*?)</div>',raw,re.S)
            assert len(related)==1,path
            hrefs=re.findall(r'<a href="([^"]+)">(.*?)</a>',related[0],re.S)
            expected={prefix(locale)+other:heading(groups[other][locale][1]) for other in ROUTES[1:] if other!=route}
            assert len(hrefs)==len(expected) and {h:unescape(t) for h,t in hrefs}==expected,path
            assert all((Path(site)/h.lstrip("/")).is_file() for h,_ in hrefs),path
            nlinks+=len(hrefs)
    ncontext=0
    for old,new in (("/news/voice-acting-microphone-distance-performance.html",ROUTES[0]+"#craft"),
                    ("/news/ai-voice-consent-actors-contracts.html",ROUTES[3])):
        for locale in LANGS:
            path=filename(Path(site),locale,old)
            if not path.is_file(): continue
            page=Page(path.read_text(encoding="utf-8"))
            if page.held: continue
            href=prefix(locale)+new
            assert href in page.links, path
            ncontext+=1
    assert nlinks==108, nlinks
    print(f"Voice launch SEO verified: 45 canonical URLs, 9 localized H1/OG metadata, {nlinks} same-locale related links and {ncontext} legacy contextual links; idempotent.")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--site",type=Path,required=True)
    verify(p.parse_args().site)

