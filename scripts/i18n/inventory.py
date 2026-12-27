"""Read-only inventory of canonical English pages eligible for translation."""
import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree.ElementTree import fromstring

ORIGIN = "https://actinguk.com"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
PUBLIC_ROOTS = frozenset("""about agents authors casting casting-opportunities coaches contact
directory-methodology editorial-policy follow guides headshots journal london-fringe-theatre
news privacy resources training voice-acting-jobs""".split())
ROUTE = re.compile(r"/(?:[a-zA-Z0-9_-][a-zA-Z0-9._-]*/)*(?:[a-zA-Z0-9_-][a-zA-Z0-9._-]*\.html)?\Z")

class SEO(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_head = False
        self.lang = None
        self.canonicals = []
        self.exclude = False

    def handle_starttag(self, tag, attrs):
        attrs = {k: v or "" for k, v in attrs}
        if tag == "html":
            self.lang = attrs.get("lang", "").strip().lower()
        if tag == "head":
            self.in_head = True
        if not self.in_head:
            return
        if tag == "link" and "canonical" in attrs.get("rel", "").lower().split():
            self.canonicals.append(attrs.get("href"))
        if tag == "meta":
            name = attrs.get("name", "").strip().lower()
            tokens = re.split(r"[\s,]+", attrs.get("content", "").lower())
            if (attrs.get("http-equiv", "").strip().lower() == "refresh"
                    or (name in {"robots", "googlebot", "bingbot"} and
                        set(tokens) & {"noindex", "none"})):
                self.exclude = True

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False

def source_path(url):
    try:
        p = urlsplit(url)
    except ValueError:
        return None
    route = p.path
    if p.scheme != "https" or p.netloc != "actinguk.com" or url != ORIGIN + route:
        return None
    if not ROUTE.fullmatch(route):
        return None
    parts = route.strip("/").split("/") if route != "/" else []
    if parts and parts[-1] in {"404.html", "index.html"}:
        return None
    if parts and (len(parts) > 1 or route.endswith("/")) and parts[0] not in PUBLIC_ROOTS:
        return None
    return route.strip("/") + "/index.html" if parts and route.endswith("/") else (route[1:] or "index.html")

def inventory(root):
    entries, excluded, duplicates = [], [], []
    root = Path(root).resolve()
    sitemap = root / "sitemap.xml"
    if sitemap.is_symlink() or not sitemap.is_file():
        raise ValueError("Root sitemap.xml must be a regular file, not a symlink")
    with sitemap.open("rb") as stream:
        data = stream.read(8_000_001)
    if len(data) > 8_000_000 or b"<!DOCTYPE" in data.upper():
        raise ValueError("Sitemap is too large or contains a document type declaration")
    document = fromstring(data)
    if document.tag != NS + "urlset":
        raise ValueError("Expected an XML urlset in sitemap.xml")
    seen = set()
    for item in document.findall(NS + "url"):
        url = (item.findtext(NS + "loc") or "").strip()
        if url in seen:
            duplicates.append(url)
            continue
        seen.add(url)
        relative = source_path(url)
        if relative is None:
            excluded.append({"url": url, "reason": "non-public-route"})
            continue
        candidate = root
        symlink = False
        for part in Path(relative).parts:
            candidate /= part
            if candidate.is_symlink():
                symlink = True
                break
        if symlink or not candidate.is_file():
            excluded.append({"url": url, "reason": "symlink" if symlink else "missing-file"})
            continue
        parser = SEO()
        parser.feed(candidate.read_text(encoding="utf-8"))
        parser.close()
        if parser.exclude or parser.canonicals != [url] or not (
                parser.lang and re.fullmatch(r"en(?:-[a-z0-9]{2,8})*", parser.lang)):
            reason = "noindex-or-redirect" if parser.exclude else (
                "noncanonical" if parser.canonicals != [url] else "non-english")
            excluded.append({"url": url, "reason": reason})
            continue
        entries.append({"url": url, "route": url[len(ORIGIN):], "file": relative,
                        "lastmod": (item.findtext(NS + "lastmod") or "").strip() or None})
    return {"entries": sorted(entries, key=lambda v: v["route"]),
            "excluded": sorted(excluded, key=lambda v: v["url"]),
            "duplicates": sorted(set(duplicates))}

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("site_root", type=Path, help="Built Pages artifact root (preferred) or repository root")
    cli.add_argument("--strict", action="store_true", help="Fail if sitemap has excluded/duplicate entries")
    args = cli.parse_args()
    result = inventory(args.site_root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.strict and (result["excluded"] or result["duplicates"] or not result["entries"]):
        raise SystemExit(1)

