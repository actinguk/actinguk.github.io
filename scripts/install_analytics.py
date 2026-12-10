#!/usr/bin/env python3
"""Install the single privacy-conscious analytics tracker on every published HTML page."""
import argparse
import hashlib
import re
from html.parser import HTMLParser
from pathlib import Path

ANALYTICS_SRC = re.compile(r"/assets/analytics(?:-[a-f0-9]{16})?\.js\Z")
TAG = '<script src="/assets/analytics.js" defer></script>'
BODY_CLOSE = re.compile(r'(?m)^[ ]*</body[ ]*>|</body[ ]*>', re.IGNORECASE)
EXCLUDE = {".git", ".github", "scripts", "templates", "content", "_site", "analytics", "statistics"}

class AnalyticsScripts(HTMLParser):
    """Find actual tracking elements even after an HTML parser rewrites their attributes."""

    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.lines = [0] + [m.end() for m in re.finditer("\n", source)]
        self.start = None
        self.spans = []
        self.feed(source)
        self.close()

    def source_offset(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        if tag == "script" and any(key == "src" and val and ANALYTICS_SRC.fullmatch(val) for key, val in attrs):
            self.start = self.source_offset()

    def handle_endtag(self, tag):
        if tag == "script" and self.start is not None:
            end = self.source.index(">", self.source_offset()) + 1
            self.spans.append((self.start, end))
            self.start = None


def tracked(source, script_tag=TAG):
    spans = AnalyticsScripts(source).spans
    if spans:
        # Retain the first tag's position, and discard later copies.
        changes = [(spans[0][0], spans[0][1], script_tag)]
        for start, end in spans[1:]:
            line_start = source.rfind("\n", 0, start) + 1
            line_end = source.find("\n", end)
            if line_end != -1 and not source[line_start:start].strip() and not source[end:line_end].strip():
                start, end = line_start, line_end + 1
            changes.append((start, end, ""))
        for start, end, replacement in reversed(changes):
            source = source[:start] + replacement + source[end:]
        return source
    if not BODY_CLOSE.search(source):
        return source
    return BODY_CLOSE.sub(lambda m: re.match(r"^[ ]*", m.group(0)).group(0) + "  " + script_tag + "\n" + m.group(0), source, count=1)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--fingerprint", action="store_true", help="Use a content-addressed asset in the published build.")
    args = parser.parse_args()
    script_tag = TAG
    if args.fingerprint:
        source = (args.site / "assets/analytics.js").read_bytes()
        digest = hashlib.sha256(source).hexdigest()[:16]
        asset = f"analytics-{digest}.js"
        script_tag = TAG.replace("analytics.js", asset)
        compiled = args.site / "assets" / asset
        if args.check:
            if not compiled.is_file() or compiled.read_bytes() != source:
                raise SystemExit("Missing or mismatched fingerprinted analytics asset")
        else:
            compiled.write_bytes(source)
    pages = [p for p in args.site.rglob("*.html")
             if not set(p.relative_to(args.site).parts) & EXCLUDE]
    missing = []
    for page in pages:
        current = page.read_text(encoding="utf-8")
        updated = tracked(current, script_tag)
        if updated != current:
            missing.append(str(page.relative_to(args.site)))
            if not args.check:
                page.write_text(updated, encoding="utf-8")
    if args.check and missing:
        raise SystemExit("Analytics script missing, nonstandard or duplicated in " + ", ".join(missing[:20]) +
                         (" ..." if len(missing) > 20 else ""))
    print("Acting UK analytics: checked", len(pages), "pages;",
          len(missing), "missing" if args.check else "updated")
if __name__ == "__main__":
    main()
