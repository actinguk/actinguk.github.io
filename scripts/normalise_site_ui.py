#!/usr/bin/env python3
"""Unify published page background and footer without changing article content or audio."""
import argparse
import hashlib
from pathlib import Path
import re

THEME = '#E6EFF0'
CSS_LINK = '<link rel="stylesheet" href="/assets/site-consistency.css">'
FOOTER = '''<footer class="site-footer" aria-label="Site footer">
  <div class="site-footer-inner">
    <div class="site-footer-brand">
      <a class="logo site-footer-logo" href="/"><img src="/assets/acting-uk-logo-transparent-20261204.webp" width="600" height="442" alt="Acting UK homepage" decoding="async" loading="lazy"></a>
      <p>Your independent guide to the craft, the career and everything in between.</p>
    </div>
    <div class="site-footer-right">
      <nav class="site-footer-links" aria-label="Footer navigation">
        <a href="/directory.html">Directory</a>
        <a href="/guides/">Guides</a>
        <a href="/journal.html">Journal</a>
        <a href="/about/">About</a>
        <a href="/editorial-policy/">Editorial policy</a>
        <a href="/contact/">Contact</a>
        <a href="/privacy/">Privacy</a>
      </nav>
      <p>© 2026 Acting UK. Original editorial graphics.</p>
    </div>
  </div>
</footer>'''
FOOTER_RE = re.compile(r'<footer\b[^>]*>[\s\S]*?</footer\s*>', re.I)
CSS_TAG_RE = re.compile(r'<link\b[^>]*\bhref=["\x27]/assets/site-consistency\.css(?:\?[^"\x27]*)?["\x27][^>]*>', re.I)
HEAD_RE = re.compile(r'</head\s*>', re.I)
BODY_RE = re.compile(r'</body\s*>', re.I)
THEME_RE = re.compile(r'<meta\b(?=[^>]*\bname\s*=\s*["\x27]theme-color["\x27])[^>]*>', re.I)
CONTENT_RE = re.compile(r'(\bcontent\s*=\s*)(["\x27]).*?\2', re.I)


def normalise(html, css_link=CSS_LINK):
    if not re.search(r'<body(?:\s|>)', html, re.I) or not BODY_RE.search(html):
        return html
    theme_tag = THEME_RE.search(html)
    if (html.count('<footer class="site-footer"') == 1
            and css_link in html and theme_tag and THEME in theme_tag.group(0)
            and FOOTER in html):
        return html
    # Remove the previous footer regardless of whether it sat inside main or a wrapper.
    html = FOOTER_RE.sub('', html)
    # Keep the footer after all sections, including homepage content after its old footer.
    # Leave the analytics script last, as required by the shared tracking installer.
    analytics = list(re.finditer(
        r'<script\b[^>]*\bsrc=["\x27]/assets/analytics\.js["\x27][^>]*>\s*</script\s*>',
        html, re.I
    ))
    if analytics:
        pos = analytics[-1].start()
        html = html[:pos] + FOOTER + '\n' + html[pos:]
    else:
        html = BODY_RE.sub(lambda m: '\n' + FOOTER + '\n' + m.group(0), html, count=1)
    if CSS_TAG_RE.search(html):
        html = CSS_TAG_RE.sub(lambda _: css_link, html, count=1)
    else:
        html = HEAD_RE.sub(lambda m: '  ' + css_link + '\n' + m.group(0), html, count=1)
    if THEME_RE.search(html):
        html = THEME_RE.sub(
            lambda m: CONTENT_RE.sub(
                lambda n: n.group(1) + n.group(2) + THEME + n.group(2), m.group(0)
            ), html
        )
    else:
        html = HEAD_RE.sub(
            lambda m: '  <meta name="theme-color" content="' + THEME + '">\n' + m.group(0),
            html, count=1
        )
    return html


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    css_file = args.site / 'assets/site-consistency.css'
    css_link = CSS_LINK
    if css_file.is_file():
        digest = hashlib.sha256(css_file.read_bytes()).hexdigest()[:12]
        css_link = CSS_LINK.replace('.css"', f'.css?v={digest}"')
    count = 0
    pages = 0
    issues = []
    for path in sorted(args.site.rglob('*.html')):
        # Private redirect and technical test are not editorial pages.
        if path.relative_to(args.site).as_posix() in {'statistics/index.html', 'news/automation-probe.html'}:
            continue
        old = path.read_text(encoding='utf-8')
        new = normalise(old, css_link)
        if new == old and not BODY_RE.search(old):
            continue
        pages += 1
        if (new.count('class="site-footer"') != 1 or new.count('/assets/site-consistency.css') != 1
                or new.count('class="logo site-footer-logo"') != 1 or FOOTER not in new):
            issues.append(str(path))
        if new != old:
            count += 1
            if not args.check:
                path.write_text(new, encoding='utf-8')
    if issues:
        raise SystemExit('UI consistency check failed: ' + ', '.join(issues))
    if args.check and count:
        raise SystemExit(f'{count} pages not normalised')
    print(f'Site UI: checked {pages} pages; updated {count} pages')


if __name__ == '__main__':
    main()
