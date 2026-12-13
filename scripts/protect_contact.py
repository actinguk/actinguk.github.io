"""Remove private editorial contact details from the exported public site."""
from pathlib import Path
import re, sys, html
from urllib.parse import unquote

address = re.compile(r'actinguk(?:@|%40|&#0*64;|&#x0*40;|&commat;)outlook\.com', re.I)
link = re.compile(r"""<a\b[^>]*href=["']mailto:actinguk(?:@|%40|&#0*64;|&#x0*40;|&commat;)outlook\.com[^"']*["'][^>]*>.*?</a>""", re.I|re.S)
for path in Path(sys.argv[1]).rglob('*'):
    if path.suffix.lower() not in {'.html','.js','.xml','.txt','.json','.css','.svg','.md','.map','.mjs'}:
        continue
    original = path.read_text(encoding='utf-8')
    clean = link.sub('<a href="/share-your-news/">Acting UK</a>', original)
    clean = address.sub('/share-your-news/', clean)
    if clean != original:
        path.write_text(clean, encoding='utf-8')
    if address.search(unquote(html.unescape(clean))):
        raise SystemExit(f'Private editorial address in {path}')
