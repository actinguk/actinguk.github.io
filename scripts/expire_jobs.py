"""Remove expired opportunities from the published Jobs pages, without editing sources.

Run AFTER locale rendering, so a changing clock cannot invalidate reviewed packs.
Dated listings use a UTC exclusive cutoff. Convert published local deadlines at
authoring time with ZoneInfo('Europe/London'); a date with no time defaults to
the following midnight in London, not midnight at the start of that date.
"""
import argparse
from datetime import date, datetime, time, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
import json
import re

CUTOFF_KEY = "data-job-expires"
UTC_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")
LOCAL_DATE = re.compile(r"\d{4}-\d{2}-\d{2}\Z")
STORY = re.compile(r"^(?:/(?:de|es|fr|it|ja|ko|uk|zh-cn))?(/news/[a-z0-9-]+\.html)$")
LONDON = ZoneInfo("Europe/London")
SCRIPT = '<script src="/assets/jobs-expiry.js" defer></script>'
LEGACY_ID = {
    "rd-ulfah-dance-artists": "2026-12-16T00:00:00Z",
    "ssco-indian-dance-performer": "2026-12-21T00:00:00Z",
    "royal-court-social-media-lead": "2027-01-05T23:30:00Z",
    "nt-creative-artworker": "2026-12-18T12:00:00Z",
    "marketing-solt": "2026-12-21T12:00:00Z",
    "camden-stages-of-change-producer": "2027-01-05T00:00:00Z",
    "marlowe-tale-of-two-cities-lighting-video": "2026-12-17T10:00:00Z",
    "sfp-john-proctor-head-hair-makeup": "2026-12-14T12:00:00Z",
    "nt-good-chance-running-wardrobe": "2026-12-14T10:00:00Z",
    "notebook-backstage-team": "2026-12-14T10:00:00Z",
    "pride-sound": "2026-12-15T17:00:00Z",
    "pride-stage": "2026-12-17T17:00:00Z",
    "regent-coordinator": "2027-01-11T10:00:00Z",
    "regent-wardrobe": "2027-01-18T11:00:00Z",
    "regent-wigs": "2027-01-18T11:00:00Z",
    "playful-production-coordinator": "2027-01-04T09:00:00Z",
    "playful-production-assistant": "2027-01-04T09:00:00Z",
    "playful-assistant-production-accountant": "2027-01-11T09:00:00Z",
    "popinjay-stage-crew": "2026-12-21T12:00:00Z",
    "dominion-box-office-clerk": "2026-12-15T00:00:00Z",
}
LEGACY_HREF = {
    "https://northernballet.wufoo.com/forms/px66ys91w9vmqj/": "2026-12-22T13:00:00Z",
    "https://www.thisisreallynice.org/about-4": "2026-12-13T22:00:00Z",
    "https://littlefishtheatre.co.uk/recruitment/": "2026-12-18T21:00:00Z",
    "https://tairrafiq.wixsite.com/terrificwriter/post/open-casting-call": "2027-01-04T12:00:00Z",
}

def cutoff(value):
    if not isinstance(value, str) or not UTC_PATTERN.fullmatch(value):
        raise ValueError(f"Use a full UTC cutoff (YYYY-MM-DDTHH:MM:SSZ): {value!r}")
    return datetime.fromisoformat(value.removesuffix("Z")+"+00:00")

def date_cutoff(day):
    if not isinstance(day, str) or not LOCAL_DATE.fullmatch(day):
        raise ValueError(f"Invalid editorial deadline date: {day!r}")
    tomorrow = date.fromisoformat(day) + timedelta(days=1)
    london_end = datetime.combine(tomorrow, time.min, tzinfo=LONDON)
    return london_end.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def secure_link(url):
    if not isinstance(url, str) or not url.startswith("https://"):
        return False
    link = urlsplit(url)
    return bool(link.hostname) and link.username is None and link.password is None

def registries(source):
    """Make new newsroom casting and manually curated entries expire automatically.

    Match newsroom by canonical story path (including localised equivalents),
    not by an employer URL which might be reused for several different calls.
    """
    editorial = json.loads((source/"news/editorial-index.json").read_text(encoding="utf-8"))
    manual_file = source/"content/jobs/verified-casting.json"
    manual = json.loads(manual_file.read_text(encoding="utf-8")) if manual_file.is_file() else []
    stories, ids = {}, {}
    if not isinstance(editorial.get("articles"), list) or not isinstance(manual, list):
        raise ValueError("Unrecognised Jobs source register")
    for row in editorial["articles"]:
        if not isinstance(row, dict) or "casting" not in str(row.get("category", "")).lower():
            continue
        match = STORY.fullmatch(str(row.get("url", "")))
        official_link, day = row.get("applicationUrl"), row.get("deadline")
        if not match or not day or not secure_link(official_link):
            continue
        known_exact = LEGACY_HREF.get(official_link)
        # Only retain an exact-time legacy override while its published day agrees.
        exact_day = cutoff(known_exact).astimezone(LONDON).date().isoformat() if known_exact else None
        stories[match[1]] = known_exact if exact_day == day else date_cutoff(day)
    for row in manual:
        if (isinstance(row, dict) and row.get("id") and row.get("deadline")
                and secure_link(row.get("applicationUrl"))):
            ids[row["id"]] = date_cutoff(row["deadline"])
    return stories, ids


class ArticleRanges(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=False)
        self.html = html
        self.offsets = [0] + [match.end() for match in re.finditer("\n", html)]
        self.stack = []
        self.sections = []
        self.articles = []
        self.feed(html)
        self.close()

    def position(self):
        line, char = self.getpos()
        return self.offsets[line - 1] + char

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section":
            self.sections.append(attrs.get("id"))
        elif tag == "article":
            raw = self.get_starttag_text()
            self.stack.append((self.position(), raw, attrs, self.sections[-1] if self.sections else None, []))
        elif tag == "a" and self.stack and attrs.get("href"):
            self.stack[-1][4].append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "section" and self.sections:
            self.sections.pop()
        elif tag == "article" and self.stack:
            start, opening, attrs, section, links = self.stack.pop()
            end_start = self.position()
            end = self.html.find(">", end_start)
            if end >= 0:
                self.articles.append((start, end + 1, opening, attrs, section, links))

def filter_page(html, now, stories=None, ids=None):
    if now.tzinfo is None:
        raise ValueError("Current time requires an offset")
    stories, ids = stories or {}, ids or {}
    replacements = []
    active_clock = False
    for start, end, opening, attrs, section, links in ArticleRanges(html).articles:
        # Watch cards are editorial reporting, even if they cite a known application.
        if section == "productions-to-watch":
            continue
        value = attrs.get(CUTOFF_KEY)
        known_application_deadline = False
        if CUTOFF_KEY not in attrs:
            id_ = attrs.get("id")
            value = ids.get(id_)
            known_application_deadline = value is not None
            if value is None:
                value = LEGACY_ID.get(id_)
            if value is None and "tile" in attrs.get("class", "").split():
                source_paths = (m[1] for href in links if (m := STORY.fullmatch(href)))
                value = next((stories[p] for p in source_paths if p in stories), None)
                if value is None:
                    value = next((LEGACY_HREF[href] for href in links if href in LEGACY_HREF), None)
                known_application_deadline = value is not None
        if value is None and CUTOFF_KEY not in attrs:
            continue
        if now >= cutoff(value):
            replacements.append((start, end, ""))
        elif CUTOFF_KEY not in attrs:
            marker = ' data-job-closing="true"' if known_application_deadline and attrs.get("data-job-kind") == "casting" and section == "paid-opportunities" else ""
            replacements.append((start, start + len(opening), opening[:-1] + f' {CUTOFF_KEY}="{value}"' + marker + '>'))
            active_clock = True
        else:
            active_clock = True
    for start, end, substitution in sorted(replacements, reverse=True):
        html = html[:start]+substitution+html[end:]
    if 'data-job-count-for=' in html:
        counts = {}
        for _, _, _, attrs, section, _ in ArticleRanges(html).articles:
            if "tile" not in attrs.get("class", "").split() or section != "paid-opportunities":
                continue
            kind=attrs.get("data-job-kind")
            counts["paid"]=counts.get("paid",0)+1
            if kind:
                counts[kind]=counts.get(kind,0)+1
            if kind == "casting" and attrs.get("data-job-closing") == "true" and CUTOFF_KEY in attrs:
                remaining = cutoff(attrs[CUTOFF_KEY]) - now
                if timedelta(0) < remaining <= timedelta(hours=48):
                    counts["closing48"] = counts.get("closing48", 0) + 1
        html = re.sub(r'(<span\b[^>]*data-job-count-for="([a-z0-9-]+)"[^>]*>)\d*(</span>)',
                      lambda m: m[1] + str(counts.get(m[2], 0)) + m[3], html)
    if 'data-voice-rendered="true"' in html:
        active_voice = [attrs for _, _, _, attrs, _, _ in ArticleRanges(html).articles
                        if "voice-job-card" in attrs.get("class","").split()]
        count = len(active_voice)
        roles=sum(int(attrs.get("data-voice-role-count","0")) for attrs in active_voice)
        html = re.sub(r'(<span data-voice-roles>)\d+(</span>)',
                      lambda m: m[1] + str(roles) + m[2], html)
        html = re.sub(r'(<span data-voice-count>)\d+(</span>)',
                      lambda m: m[1] + str(count) + m[2], html)
        html = re.sub(r'<p id="voice-filter-empty"(?: hidden)?>',
                      '<p id="voice-filter-empty"' + (' hidden' if count else '') + '>', html)
    if (active_clock or "data-job-filters" in html or "data-voice-filters" in html) and SCRIPT not in html:
        if "</body>" not in html:
            raise ValueError("Jobs page missing body ending")
        html = html.replace("</body>", SCRIPT + "</body>", 1)
    return html

def run(site, now, source=None):
    stories, ids = registries(source) if source is not None else ({}, {})
    routes = [site/"casting-opportunities"/"index.html", *sorted(site.glob("*/casting-opportunities/index.html"))]
    if not routes[0].is_file():
        raise FileNotFoundError(routes[0])
    voice = site/"voice-acting-jobs"/"index.html"
    if voice.is_file():
        routes += [voice, *sorted(site.glob("*/voice-acting-jobs/index.html"))]
    for page in routes:
        page.write_text(filter_page(page.read_text(encoding="utf-8"), now, stories, ids), encoding="utf-8")
    return len(routes)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--source", type=Path, default=Path("."))
    args = parser.parse_args()
    print(f"Applied Jobs expiry to {run(args.site, datetime.now(timezone.utc), args.source)} editions")
