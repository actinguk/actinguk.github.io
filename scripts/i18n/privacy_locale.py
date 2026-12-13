"""Exact-source display-only adapter for the eight translated privacy routes."""
import hashlib
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re

ROUTE = "/privacy/"
ASSET = "privacy-locale-full.js"
LOCALES = frozenset(("de", "fr", "es", "ko", "zh-cn", "ja", "it", "uk"))
CANONICAL = "306c6438a0dd9faa563f0b8477d52dcc0b7770dfd1683a7e80afe977f5fc95cf"
ANALYTICS = "7336bccdb7fd632b145245167314cf96b9d7911f7b8af5c5acb82d3921854455"
KEYS = frozenset("on off title close closeAria settings explanation more preferences performance confirm decline accept intro".split())
CONTROL = '<div id="google-analytics-controls" hidden>'
SKIP = '<a class="skip" href="#main" data-au-privacy>'
BODY = "</body>"
HERE = Path(__file__).resolve().parent


def checked_copy(source, raw, locale):
    if locale not in LOCALES or hashlib.sha256(raw.encode()).hexdigest() != CANONICAL:
        raise ValueError("privacy canonical source drift")
    asset = source / "assets/analytics.js"
    if (asset.is_symlink() or not asset.is_file() or asset.stat().st_size > 100000
            or hashlib.sha256(asset.read_bytes()).hexdigest() != ANALYTICS):
        raise ValueError("privacy analytics source drift")
    data = json.loads((HERE / "privacy-display-copy.json").read_text(encoding="utf-8"))
    if set(data) != LOCALES:
        raise ValueError("privacy display locales changed; re-review before publishing")
    copy = data[locale]
    if not isinstance(copy,dict) or set(copy) != KEYS or any(
        not isinstance(v,str) or not v.strip() or len(v)>300 or re.search(r"[\x00-\x1f\x7f]",v)
        for v in copy.values()):
        raise ValueError("malformed privacy consent display map")
    return copy


class MarkerAudit(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.markers = []
        self.footer = False
        self.feed(html)
        self.close()

    def handle_starttag(self,tag,attrs):
        if tag == "footer":
            self.footer = True
        keys = dict(attrs)
        if "data-au-privacy" in keys:
            self.markers.append((tag, keys.get("href"), self.footer))

    def handle_endtag(self,tag):
        if tag == "footer":
            self.footer = False


def apply_display(html, locale, copy):
    if locale not in LOCALES or html.count(CONTROL)!=1 or html.count(BODY)!=1:
        raise ValueError("unexpected privacy page display shape")
    before = MarkerAudit(html).markers
    footer = ("a", f"/{locale}/privacy/", True)
    if before == [("a", "#main", False), footer] and html.count(SKIP)==1:
        html = html.replace(SKIP, '<a class="skip" href="#main">', 1)
    if MarkerAudit(html).markers != [footer]:
        raise ValueError("localized privacy footer marker not unique")
    attribute = escape(json.dumps(copy,ensure_ascii=False,separators=(",",":")), quote=True)
    html = html.replace(CONTROL, CONTROL[:-1]+f' data-ga4-display-copy="{attribute}">', 1)
    return html.replace(BODY, f'<script src="/assets/{ASSET}" defer></script>\n'+BODY, 1)
