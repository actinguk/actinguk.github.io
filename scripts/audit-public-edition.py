"""Verify a real public edition independently of publishing and distribution."""
import concurrent.futures as futures
from datetime import datetime, time
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import time as clock
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ORIGIN = "https://actinguk.com"
LONDON = ZoneInfo("Europe/London")
CUTOFF = time(11, 30)
ARTICLE = re.compile(r"/(?:news|london-fringe-theatre)/[a-z0-9-]+\.html")
AUDIO = re.compile(r"/assets/audio/[a-zA-Z0-9_./-]+\.mp3")

class Page(HTMLParser):
    def __init__(self, body):
        super().__init__()
        self.links, self.canonical, self.dates, self.audio = set(), set(), set(), set()
        self.hero = None
        self.in_hero = False
        self.in_caption = False
        self.caption = False
        self.feed(body)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "article":
            self.in_hero = "call-sheet-lead" in a.get("class", "").split()
        if tag == "a" and a.get("href"):
            href = a["href"]
            self.links.add(href)
            if self.in_hero and self.hero is None and ARTICLE.fullmatch(href):
                self.hero = href
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical.add(a.get("href"))
        if tag == "time":
            self.dates.add(a.get("datetime"))
        if tag in ("audio", "source", "a"):
            value = a.get("src") or a.get("href") or ""
            if AUDIO.fullmatch(value) and ".." not in value:
                self.audio.add(value)
        if tag == "figcaption":
            self.in_caption = True

    def handle_endtag(self, tag):
        if tag == "article":
            self.in_hero = False
        if tag == "figcaption":
            self.in_caption = False

    def handle_data(self, text):
        if self.in_caption and text.strip():
            self.caption = True

def get(path, maximum=4_000_000, sample=False):
    if datetime.now(LONDON).time() >= CUTOFF:
        raise TimeoutError("London morning audit window closed")
    expected = ORIGIN + path
    headers = {"User-Agent": "ActingUK-Public-Edition-Audit/1.0", "Cache-Control": "no-cache"}
    if sample:
        headers["Range"] = "bytes=0-1023"
    with urlopen(Request(expected, headers=headers), timeout=12) as response:
        if response.status not in (200, 206) or response.geturl() != expected:
            raise ValueError(f"Unexpected HTTP response for {path}")
        return response.headers.get_content_type(), response.read(maximum)

def audit(day, quota):
    rows = [row for row in json.loads(get("/news/editorial-index.json")[1])["articles"] if row.get("date") == day]
    indexed = {row["url"]: row for row in rows}
    if len(rows) != len(indexed) or any(not ARTICLE.fullmatch(url) for url in indexed):
        return ["Invalid or duplicate current-day public article URL"]
    counts = {section: sum(url.startswith(f"/{section}/") and row.get("editorialSupplement") is not True for url, row in indexed.items()) for section in quota}
    gaps = [f"{s}: {counts[s]}/{n}" for s,n in quota.items() if counts[s] != n]
    if gaps:
        return ["Public story count: " + ", ".join(gaps)]
    home = Page(get("/")[1].decode("utf-8"))
    errors = [f"Homepage is missing {url}" for url in indexed if url not in home.links]
    last_news = next((r["url"] for r in reversed(rows) if r["url"].startswith("/news/")), None)
    if home.hero != last_news:
        errors.append("Homepage hero does not match the latest Industry story")
    manifest = json.loads(get("/assets/audio/manifest.json")[1])
    audio = {row["article"]: row["audio"] for row in manifest["articles"] if row.get("article") in indexed}
    def check(url):
        try:
            typ, body = get(url)
            parsed = Page(body.decode("utf-8"))
            if typ != "text/html" or parsed.canonical != {ORIGIN+url} or day not in parsed.dates:
                return f"{url}: public canonical/date mismatch"
            if not parsed.caption or not indexed[url].get("image", {}).get("credit"):
                return f"{url}: missing image credit"
            mp3 = audio.get(url, "")
            if mp3 not in parsed.audio:
                return f"{url}: public narration not linked"
            mime, chunks = get(mp3, maximum=1024, sample=True)
            if not mime.startswith("audio/") or not chunks:
                return f"{url}: public narration unavailable"
        except Exception as exc:
            return f"{url}: {exc}"
        return None
    with futures.ThreadPoolExecutor(max_workers=5) as pool:
        errors.extend(x for x in pool.map(check, indexed) if x)
    return errors

def main():
    quota = json.loads(Path("scripts/editorial-quota.json").read_text())
    errors = ["Audit could not start before the 11:30 London cutoff"]
    while datetime.now(LONDON).time() < CUTOFF:
        now = datetime.now(LONDON)
        try:
            errors = audit(now.date().isoformat(), quota)
        except Exception as exc:
            errors = [str(exc)]
        if not errors:
            print("Public edition verified: " + ", ".join(f"{s} {n}/{n}" for s,n in quota.items()))
            return 0
        print("Pending: " + "; ".join(errors), flush=True)
        if (datetime.combine(now.date(), CUTOFF, LONDON)-datetime.now(LONDON)).total_seconds() < 65:
            break
        clock.sleep(35)
    for error in errors:
        print("::error::"+error)
    return 1

if __name__ == "__main__":
    sys.exit(main())
