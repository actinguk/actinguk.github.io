"""Source-bound localized journal index and its isolated filter."""
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit
import re
from static_locale import render as render_static

ROUTE = "/journal.html"
ORIGINAL = '<script src="/assets/journal.js"></script>'
LOCALIZED = '<script src="/assets/journal-locale.js" defer></script>'
TOPICS = ("All", "Auditions", "London life", "Money & career", "International", "AI & rights", "Headshots")
SCRIPTS = (("ld", ""), ("src", "/assets/journal.js"), ("src", "/assets/analytics.js"))
class Shape(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.cards, self.buttons, self.assets, self.links, self.ids, self.scripts, self.dates = [], [], [], [], [], [], []
        self.active = None
        self.feed(html)
        self.close()
    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if tag == "script":
            self.scripts.append(("ld", "") if attrs.get("type") == "application/ld+json" else ("src", attrs.get("src")))
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "button" and "data-filter" in attrs:
            self.buttons.append((attrs["data-filter"], attrs.get("aria-pressed")))
        if "qa" in attrs.get("class", "").split():
            if tag != "article" or self.active is not None:
                raise ValueError("journal card shape changed")
            self.active = (attrs.get("id"), attrs.get("data-topic"), attrs.get("data-search"), [])
            self.cards.append(self.active)
        if tag == "a":
            link = tuple(attrs.get(k) for k in ("href", "target", "rel"))
            self.links.append(link)
            if self.active is not None:
                self.active[-1].append(link)
        if tag in {"img", "source", "audio", "video"}:
            self.assets.append((tag, tuple((k, v) for k, v in pairs if k not in {"alt", "title"})))
        if tag == "time":
            self.dates.append(attrs.get("datetime"))
    def handle_endtag(self, tag):
        if tag == "article":
            self.active = None
    def validate(self):
        if self.buttons != [(key, "true" if key == "All" else "false") for key in TOPICS]:
            raise ValueError("journal filters changed")
        for key in ("search", "clear", "result", "empty", "filters", "questionsList"):
            if self.ids.count(key) != 1:
                raise ValueError(f"unexpected journal control: {key}")
        if len(self.cards) != 24:
            raise ValueError("journal item count changed")
        targets = set()
        for key, topic, alias, links in self.cards:
            if not key or self.ids.count(key) != 1 or topic not in TOPICS[1:] or not alias or len(links) != 1:
                raise ValueError("unexpected journal item")
            url = urlsplit(links[0][0] or "")
            if url.scheme or url.netloc or url.query or url.fragment or not re.fullmatch(r"/?journal/[a-z0-9-]+\.html", url.path):
                raise ValueError("non-journal item target")
            targets.add(url.path.lstrip("/"))
        if len(targets) != 24:
            raise ValueError("duplicate journal item target")
def digest(s):
    return sha256(s.encode("utf-8")).hexdigest()
def render(source, script, pack, lang):
    if pack.get("route") != ROUTE or pack.get("reviewed") is not True or pack.get("script_sha256") != digest(script):
        raise ValueError("unreviewed or stale journal translation")
    count = pack.get("count")
    if not isinstance(count, str) or not count.strip() or len(count) > 160 or any(ord(c) < 32 for c in count):
        raise ValueError("invalid journal count")
    if count.count("{shown}") != 1 or count.count("{total}") != 1 or re.search("[{}]", count.replace("{shown}", "").replace("{total}", "")):
        raise ValueError("invalid journal placeholders")
    old = Shape(source)
    old.validate()
    if tuple(old.scripts) != SCRIPTS:
        raise ValueError("canonical journal scripts changed")
    page = render_static(source, pack, lang)
    new = Shape(page)
    new.validate()
    for attr in ("cards", "links", "assets", "ids", "dates", "scripts", "buttons"):
        if getattr(old, attr) != getattr(new, attr):
            raise ValueError(f"journal {attr} changed")
    page, a = re.subn(r'<script type="application/ld\+json">[\s\S]*?</script>', "", page)
    page, b = re.subn(re.escape(ORIGINAL), lambda _: LOCALIZED, page)
    page, c = re.subn(r'id="result"', lambda m: m[0] + ' data-journal-count="' + escape(count.strip(), quote=True) + '"', page)
    if (a, b, c) != (1, 1, 1):
        raise ValueError("journal script or count not replaced exactly once")
    return page
