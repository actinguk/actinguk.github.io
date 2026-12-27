import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from voice_sitemap import BASE, ROUTES, LANGS, LABELS, CONTEXT, NS, XHTML, Page, filename, prefix, generate

class VoiceSitemapTest(unittest.TestCase):
    def make(self, site, locales=("", "de"), bad=False, held=False):
        (site/"sitemap.xml").write_text("<root>unchanged</root>")
        for route in ROUTES:
            for locale in locales:
                path=filename(site,locale,route);path.parent.mkdir(parents=True,exist_ok=True)
                href=BASE+prefix(locale)+route
                alts='<link rel="alternate" hreflang="x-default" href="'+BASE+route+'">'
                for l in locales:
                    if held and l=="de":continue
                    alts+='<link rel="alternate" hreflang="'+LANGS[l]+'" href="'+BASE+prefix(l)+route+'">'
                if bad and locale=="de":alts=alts.replace('hreflang="en-GB"','hreflang="de"')
                robots="noindex" if held and locale=="de" else "index,follow"
                path.write_text('<html lang="'+LANGS[locale]+'"><head><link rel="canonical" href="'+href+'"><meta name="robots" content="'+robots+'"><meta name="description" content="Description"><meta property="og:title" content="Voice acting"><title>Voice</title>'+alts+'</head><body><h1>Voice jobs</h1></body></html>')
        for locale in locales:
            for route,_ in CONTEXT:
                f=filename(site,locale,route);f.parent.mkdir(parents=True,exist_ok=True)
                f.write_text('<html lang="'+LANGS[locale]+'"><head><link rel="canonical" href="'+BASE+prefix(locale)+route+'"><meta name="robots" content="index,follow"></head><body><section class="hero"><p class="lead">Original text</p></section></body></html>')
    def test_two_locales_and_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            site=Path(tmp);self.make(site)
            self.assertEqual(generate(site),10);self.assertEqual(generate(site),10)
            self.assertEqual((site/"sitemap.xml").read_text(),"<root>unchanged</root>")
            rows=ET.parse(site/"voice-sitemap.xml").getroot().findall(f"{{{NS}}}url")
            self.assertEqual(len(rows),10)
            self.assertEqual(len({x.findtext(f"{{{NS}}}loc") for x in rows}),10)
            self.assertTrue(all(len(x.findall(f"{{{XHTML}}}link"))==3 for x in rows))
            hub=filename(site,"de",ROUTES[0]).read_text()
            self.assertEqual(hub.count('"@type": "CollectionPage"'),1)
            self.assertEqual(hub.count('"@type": "BreadcrumbList"'),1)
            for locale in ("","de"):
                for route,frag in CONTEXT:
                    p=filename(site,locale,route).read_text()
                    self.assertEqual(p.count("voice-contextual-link"),1)
                    self.assertIn(prefix(locale)+ROUTES[0]+frag,p)
    def test_missing_english_and_nonreciprocal_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            site=Path(tmp);self.make(site,bad=True)
            with self.assertRaises(ValueError):generate(site)
            filename(site,"",ROUTES[0]).unlink()
            with self.assertRaises(ValueError):generate(site)
    def test_held_locale_skips_and_noindex_context_not_modified(self):
        with tempfile.TemporaryDirectory() as tmp:
            site=Path(tmp);self.make(site,held=True)
            p=filename(site,"",CONTEXT[0][0]);raw=p.read_text().replace("index,follow","noindex")
            p.write_text(raw)
            self.assertEqual(generate(site),5)
            self.assertEqual(p.read_text(),raw)
            self.assertNotIn("voice-contextual-link",filename(site,"de",CONTEXT[0][0]).read_text())
