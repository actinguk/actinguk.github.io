"""Render one reviewed edition of the coaches index and its fixed filter."""
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit

from static_locale import render as render_static

ROUTE = "/coaches.html"
SCRIPT = '<script src="/assets/coaches.js"></script>'
LOCALE_SCRIPT = '<script src="/assets/coaches-locale.js" defer></script>'
LOCALE_CSS = '<link rel="stylesheet" href="/assets/coaches-locale.css">'
ANALYTICS = ("src", "/assets/analytics.js")
JSON_LD = re.compile(r'<script type="application/ld\+json">[\s\S]*?</script>')
GROUPS = ("screen", "auditions", "craft", "specialist")
GROUP_COUNTS = (11, 12, 12, 4)


class Directory(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.groups, self.cards, self.scripts, self.assets, self.times, self.ids = [], [], [], [], [], []
        self.card = None
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, pairs):
        a = dict(pairs)
        classes = a.get("class", "").split()
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "script":
            if ("type", "application/ld+json") in pairs:
                self.scripts.append(("jsonld", ""))
            elif "src" in a:
                self.scripts.append(("src", a["src"]))
            else:
                self.scripts.append(("inline", ""))
        if "coach-group" in classes:
            self.groups.append((a.get("id"), a.get("data-group")))
        if "coach-card" in classes:
            if tag != "article" or self.card is not None or not self.groups:
                raise ValueError("invalid card shape")
            self.card = (self.groups[-1][0], a.get("data-kind"), a.get("data-search"), [])
            self.cards.append(self.card)
        if tag == "a" and self.card is not None:
            self.card[-1].append(a.get("href", ""))
        if tag in {"img", "source", "audio", "video"}:
            self.assets.append((tag, tuple(a.get(k) for k in ("src", "srcset", "width", "height", "loading", "poster"))))
        if tag == "time":
            self.times.append(a.get("datetime"))

    def handle_endtag(self, tag):
        if tag == "article" and self.card is not None:
            self.card = None

    def validate(self):
        if self.groups != [(g, g) for g in GROUPS]:
            raise ValueError("coach grouping has changed")
        if [sum(group == g for group, *_ in self.cards) for g in GROUPS] != list(GROUP_COUNTS):
            raise ValueError("coach cardinality has changed")
        names = []
        for group, kind, alias, links in self.cards:
            if group != kind or not alias or len(links) != 2 or links[0] != links[1]:
                raise ValueError("coach kind, alias or links have changed")
            link = urlsplit(links[0])
            if link.netloc not in {"", "actinguk.com"} or link.query or link.fragment or not re.fullmatch(r"/coaches/[a-z0-9-]+\.html", link.path):
                raise ValueError("coach profile target has changed")
            names.append(link.path)
        if len(set(names)) != sum(GROUP_COUNTS):
            raise ValueError("duplicate coach profile")
        for key in ("search", "filter", "clear", "count", "empty"):
            if self.ids.count("coach-" + key) != 1:
                raise ValueError("coach filter control has changed")
        return names


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def render(source, script, pack, language):
    if pack.get("route") != ROUTE or pack.get("reviewed") is not True:
        raise ValueError("unreviewed or wrong coach index pack")
    if pack.get("script_sha256") != digest(script):
        raise ValueError("coach filter source revision changed")
    count = pack.get("count")
    if (not isinstance(count, str) or not count.strip() or len(count) > 200
        or any(ord(c) < 32 for c in count)
        or count.count("{shown}") != 1 or count.count("{total}") != 1
        or re.search(r"[{}]", count.replace("{shown}", "").replace("{total}", ""))):
        raise ValueError("invalid reviewed coach filter count template")
    old = Directory(source)
    old.validate()
    if old.scripts != [("jsonld", ""), ("src", "/assets/coaches.js"), ANALYTICS]:
        raise ValueError("coach directory scripts changed")
    page = render_static(source, pack, language)
    current = Directory(page)
    if current.validate() != old.validate() or (current.groups, current.cards, current.assets, current.times, current.ids) != (old.groups, old.cards, old.assets, old.times, old.ids):
        raise ValueError("localized coach cards, imagery or structure changed")
    page, n1 = JSON_LD.subn("", page)
    page, n2 = re.subn(re.escape(SCRIPT), lambda _: LOCALE_SCRIPT, page)
    page, n3 = re.subn(r'id="coach-count"', lambda m: m[0] + ' data-coach-count="' + escape(count.strip(), quote=True) + '"', page)
    if (n1, n2, n3) != (1, 1, 1):
        raise ValueError("cannot install the localized coach filter exactly once")
    page, n = re.subn(r"</head>", lambda _: LOCALE_CSS + "</head>", page)
    if n != 1:
        raise ValueError("missing unique coach directory head")
    return page
