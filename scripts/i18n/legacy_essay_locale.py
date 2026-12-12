"""Narrow static rendering gate for audited canonical legacy editorial essays."""
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re

APPROVED = json.loads(Path(__file__).with_name('legacy_essay_routes.json').read_text(encoding='utf-8'))
CORRECTED_PHOTO_ROUTE = '/news/bfi-innovation-fund-ethical-screen-technology-2026.html'
CORRECTED_PHOTO_SHA256 = 'cae784eed8cbecee8ca134093ca75f7e744eabd083fbe1b27e33909a8039cdfb'
LEAR_ROUTE = '/london-fringe-theatre/lear-ian-mckellen-yard.html'
LEAR_SHA256 = '06f1cfba636dc6b02eb08d3e94acfcb783d30767d2a0832d34494264de627615'
PHOTO_ROUTES = {
    CORRECTED_PHOTO_ROUTE: (
        CORRECTED_PHOTO_SHA256,
        'https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6a/BFI_Southbank_2025-08-21.jpg/960px-BFI_Southbank_2025-08-21.jpg',
        '960', '542',
    ),
    LEAR_ROUTE: (
        LEAR_SHA256,
        'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a7/McKellenRichmnd040219-7_%2846275369454%29_%28cropped%29.jpg/960px-McKellenRichmnd040219-7_%2846275369454%29_%28cropped%29.jpg',
        '960', '942',
    ),
}
APPROVED.update({route: entry[0] for route, entry in PHOTO_ROUTES.items()})
AUDIO_PATH = '/assets/article-audio.js'
AUDIO_SHA256 = '3d9de5fc738e212f8d7d4a8497ee23208683d42436b6a927a011fa264b1111d7'
SCRIPT_OPENINGS = ('<script type="application/ld+json">',
                   '<script src="/assets/article-audio.js" defer>',
                   '<script src="/assets/analytics.js" defer>')
SCRIPT_BLOCK = re.compile(r'<script\b[^>]*>[\s\S]*?</script>', re.I)
OG_LOCALE = '<meta property="og:locale" content="en_GB">'
AUDIO_MARKUP = {'audio','source','video','iframe','template','embed','object','track','button','input','form','select','textarea'}
MEDIA_EXT = re.compile(r'\.(?:aiff?|aac|m4a|m4v|mp3|mp4|ogg|opus|wav|webm)(?:[?#].*)?\s*$', re.I)


class EssayMarkup(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.scripts = []
        self.script = None
        self.essay_count = 0
        self.og_count = 0
        self.content_classes = []
        self.photos = []
        self.feed(source)
        self.close()
        if self.script is not None:
            raise ValueError('Unclosed legacy essay script')

    def handle_startendtag(self, tag, attrs):
        if tag == 'script':
            raise ValueError('Self-closing legacy essay script')
        self.handle_starttag(tag, attrs)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for k, v in attrs:
            if k.startswith('on') or (v and (
                (k in {'src','href','poster','srcset','data-src'} and
                 (MEDIA_EXT.search(v) or v.strip().lower().startswith(('javascript:', 'data:', 'blob:'))))
            )):
                raise ValueError('Active legacy essay attribute')
        classes = (a.get('class') or '').split()
        if tag in AUDIO_MARKUP or 'controls' in a or 'article-audio' in classes or any(
            k.startswith('data-audio') or k.startswith('data-article-audio') for k in a
        ):
            raise ValueError('Legacy essay contains media or an active control')
        if tag == 'div' and 'content' in classes:
            self.content_classes.append(classes)
            if 'essay-prose' in classes:
                self.essay_count += 1
        if tag == 'img':
            self.photos.append(a)
        if tag == 'meta' and (a.get('property') or '').lower() == 'og:locale':
            self.og_count += 1
        if tag == 'script':
            op = self.get_starttag_text()
            if self.script is not None or op not in SCRIPT_OPENINGS or any(s[0] == op for s in self.scripts):
                raise ValueError('Unsupported or duplicate script in legacy essay')
            self.script = [op, '']

    def handle_data(self, data):
        if self.script is not None:
            self.script[1] += data

    def handle_endtag(self, tag):
        if tag != 'script':
            return
        if self.script is None:
            raise ValueError('Unexpected closing legacy essay script')
        opening, payload = self.script
        if opening == SCRIPT_OPENINGS[0]:
            if not isinstance(json.loads(payload), dict):
                raise ValueError('Unsupported legacy essay structured-data payload')
        elif payload.strip():
            raise ValueError('Nonempty source-script payload in legacy essay')
        self.scripts.append(self.script)
        self.script = None


def validate_markup(source, route=None):
    p = EssayMarkup(source)
    if route in PHOTO_ROUTES:
        _, expected_src, expected_width, expected_height = PHOTO_ROUTES[route]
        if p.content_classes != [['content']] or p.og_count != 0 or len(p.photos) != 1:
            raise ValueError('Unexpected corrected archival photo article shape')
        img = p.photos[0]
        if img.get('src') != expected_src or (img.get('width'),img.get('height')) != (expected_width,expected_height) or not img.get('alt','').strip():
            raise ValueError('Unexpected corrected archival photo or missing alt')
    elif p.essay_count != 1 or p.og_count != 1 or source.count(OG_LOCALE) != 1:
        raise ValueError('Unexpected legacy essay container/metadata')
    if tuple(p[0] for p in p.scripts) != SCRIPT_OPENINGS or len(SCRIPT_BLOCK.findall(source)) != 3:
        raise ValueError('Incomplete legacy essay script set')


def validate_essay(source, route, source_root):
    if route not in APPROVED:
        raise ValueError('Legacy essay route is not approved')
    if hashlib.sha256(source.encode('utf-8')).hexdigest() != APPROVED[route]:
        raise ValueError('Audited legacy essay revision changed')
    asset = source_root / AUDIO_PATH.lstrip('/')
    if (asset.is_symlink() or not asset.is_file() or asset.stat().st_size > 8192 or
            hashlib.sha256(asset.read_bytes()).hexdigest() != AUDIO_SHA256):
        raise ValueError('Audited inert audio asset changed')
    validate_markup(source, route)


def clean_locale(source, route):
    # Only called on successful exact-source locale rendering, never the site's English result.
    validate_markup(source, route)
    return SCRIPT_BLOCK.sub('', source).replace(OG_LOCALE, '', 1)
