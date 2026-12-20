#!/usr/bin/env python3
"""Remove standalone editorial references from rendered pages, not newsroom inputs."""
import argparse
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

# Editorial layouts share the sources class across all language editions.
# The agency directory and coach profiles use it for separate research notes.
SECTIONS = {"news", "london-fringe-theatre", "journal", "guides", "resources"}
sys.path.insert(0, str(Path(__file__).parent / "i18n"))
from article_locale import FIELDS, KEYS, LOCALES

LABEL = "Sources and further information"
LABELS = {LABEL.casefold(), "sources & further reading", "source & further reading"}
LABELS.update(labels[KEYS.index(LABEL)].casefold() for labels in FIELDS.values())
HEADING = re.compile(r"<(h[2-6])\b[^>]*>(.*?)</\1\s*>", re.I | re.S)
TAGS = re.compile(r"<[^>]+>")
LINK_ONLY = re.compile(
    r"""\s*<p\b[^>]*>\s*<a\b[^>]+>(?:(?!</a\s*>|</p\s*>).)*</a\s*>\s*</p\s*>""",
    re.I | re.S,
)

def normalized(text):
    return " ".join(unescape(TAGS.sub("", text)).split()).casefold()


class Containers(HTMLParser):
    def __init__(self, html, editorial):
        super().__init__(convert_charrefs=False)
        self.line_starts = [0] + [m.end() for m in re.finditer("\n", html)]
        self.html = html
        self.editorial = editorial
        self.active = None
        self.ranges = []
        self.feed(html)
        self.close()
        if self.active:
            raise ValueError("Unclosed editorial sources panel")

    def absolute_position(self):
        line, col = self.getpos()
        return self.line_starts[line - 1] + col

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_starttag(self, tag, attrs):
        if self.active:
            if tag == self.active[0]:
                self.active[2] += 1
            return
        if tag in {"div", "section", "aside"} and "sources" in (dict(attrs).get("class") or "").split():
            self.active = [tag, self.absolute_position(), 1]

    def handle_endtag(self, tag):
        if not self.active or self.active[0] != tag:
            return
        self.active[2] -= 1
        if self.active[2]:
            return
        _, start, _ = self.active
        self.active = None
        end = self.html.index(">", self.absolute_position()) + 1
        if self.editorial or any(normalized(h[2]) in LABELS for h in HEADING.finditer(self.html, start, end)):
            self.ranges.append((start, end))


def remove(html, path):
    parts = Path(path).parts
    if parts and parts[0] in LOCALES:
        parts = parts[1:]
    spans = []
    if "sources" in html.lower():
        spans = Containers(html, bool(parts and parts[0] in SECTIONS)).ranges
    removed = list(spans)
    # Older stories used a heading and a run of link-only paragraphs,
    # without wrapping them. Stop before prose, notes, and other headings.
    for h in HEADING.finditer(html):
        if normalized(h[2]) not in LABELS or any(a <= h.start() < b for a, b in spans):
            continue
        end = h.end()
        while (link := LINK_ONLY.match(html, end)):
            end = link.end()
        if end == h.end():
            raise ValueError("Unexpected standalone sources markup")
        removed.append((h.start(), end))
    for start, end in sorted(removed, reverse=True):
        before = html.rfind("\n", 0, start) + 1
        if not html[before:start].strip() and re.match(r"[ \t]*\r?\n", html[end:]):
            end += re.match(r"[ \t]*\r?\n", html[end:]).end()
            start = before
        html = html[:start] + html[end:]
    return html, len(removed)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--site", type=Path, required=True)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    if not (args.site / "index.html").is_file():
        p.error("Pass the rendered site directory")
    pages = blocks = 0
    for path in sorted(args.site.rglob("*.html")):
        original = path.read_text(encoding="utf-8")
        try:
            result, n = remove(original, path.relative_to(args.site))
        except ValueError as e:
            raise SystemExit(f"{path}: {e}") from e
        if n:
            if args.check:
                raise SystemExit(f"{path}: public editorial sources panel remains")
            path.write_text(result, encoding="utf-8")
            pages += 1
            blocks += n
    print(f"Removed {blocks} editorial sources panels from {pages} public pages.")


if __name__ == "__main__":
    main()
