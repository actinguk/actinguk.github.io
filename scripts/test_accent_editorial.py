"""Test the accent article overlay and MP3 retention without network or model."""
import json
import re
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from voice_sitemap import BASE,LANGS,NS,XHTML,Page,prefix,filename
from accent_editorial import ROUTE,MARKER,read_feature,prepare,finalize,CITATION_MAP,CITATION_LABELS
from affiliate_editorial import route

ROOT=Path(__file__).resolve().parents[1]
MP3="/assets/audio/"+"a"*64+".mp3"

class AccentEditorialTests(unittest.TestCase):
    def test_preparation_overlay_and_fallback(self):
        feature=read_feature(ROOT)
        others=json.loads((ROOT/"content/affiliate/guides.json").read_text())["records"]
        with tempfile.TemporaryDirectory() as tmp:
            site=Path(tmp)
            (site/"robots.txt").write_text("User-agent: *\n")
            for locale,lang in LANGS.items():
                for r in ["/guides/",*[route(x) for x in others]]:
                    path=filename(site,locale,r);path.parent.mkdir(parents=True,exist_ok=True)
                    edition=' data-au-edition="{}"' if locale else ""
                    path.write_text(f'<html lang="{lang}"{edition}><head><link rel="canonical" href="{BASE+prefix(locale)+r}"></head><body><main><p class="lead">Intro</p></main></body></html>')
            prepare(ROOT,site)
            original=filename(site,"",ROUTE).read_text()
            self.assertEqual(original.count('class="voice-reference"'),len(CITATION_MAP))
            self.assertTrue(all(label in original or label.replace("&","&amp;") in original for label in CITATION_LABELS))
            self.assertNotIn("article-audio",original)
            self.assertEqual(Page(original).alts,[])
            (site/"assets/audio").mkdir(parents=True)
            (site/MP3.lstrip("/")).write_bytes(b"test")
            (site/"assets/audio/manifest.json").write_text(json.dumps({"articles":[{"article":ROUTE,"audio":MP3,"duration_seconds":12,"bytes":4}]}))
            finalize(ROOT,site)
            expected={v:BASE+prefix(k)+ROUTE for k,v in LANGS.items()};expected["x-default"]=BASE+ROUTE
            for locale,lang in LANGS.items():
                path=filename(site,locale,ROUTE);raw=path.read_text();parsed=Page(raw)
                self.assertEqual(parsed.lang,lang)
                self.assertIn('class="accent-byline"',raw)
                self.assertIn('href="https://www.kirill.co.uk/about-me"',raw)
                self.assertIn('href="https://www.kirill.co.uk/headshot-photographer/actor"',raw)
                self.assertEqual(raw.count('data-accent-author-bio="true"'),1)
                schema=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',raw,re.S)[1])
                self.assertEqual(schema["author"]["@type"],"Person")
                self.assertEqual(schema["author"]["name"],"Kirill Kozlov")
                self.assertEqual(schema["publisher"]["name"],"Acting UK")
                self.assertEqual(parsed.canon,[BASE+prefix(locale)+ROUTE])
                self.assertEqual(dict(parsed.alts),expected)
                self.assertEqual(len(parsed.alts),10)
                self.assertEqual(raw.count("<audio "),1)
                self.assertIn(MP3,raw)
                self.assertEqual("voice-english-audio" in raw, bool(locale))
                self.assertEqual(raw.count('class="voice-reference"'),len(CITATION_MAP))
                self.assertEqual(sum(('href="'+ref["url"]+'"') in raw for ref in feature["sources"]),len(feature["sources"]))
                for r in ["/guides/",*[route(x) for x in others]]:
                    related=filename(site,locale,r).read_text()
                    self.assertEqual(related.count(MARKER),1)
                    self.assertIn(prefix(locale)+ROUTE,related)
            urls=ET.parse(site/"accent-sitemap.xml").getroot()
            self.assertEqual(len(urls),9)
            self.assertTrue(all(len(x.findall(f"{{{XHTML}}}link"))==10 for x in urls))
            self.assertIn(BASE+"/accent-sitemap.xml",(site/"robots.txt").read_text())
            finalize(ROOT,site)
            self.assertEqual(filename(site,"","/guides/").read_text().count(MARKER),1)
        with tempfile.TemporaryDirectory() as tmp:
            site=Path(tmp);(site/"guides").mkdir();(site/"guides/index.html").write_text('<html lang="en-GB"><head></head><body><p class="lead">Intro</p></body></html>');(site/"robots.txt").write_text("")
            prepare(ROOT,site);finalize(ROOT,site,fallback=True)
            self.assertEqual(Page(filename(site,"",ROUTE).read_text()).alts,[])
            self.assertEqual(len(ET.parse(site/"accent-sitemap.xml").getroot()),1)
            self.assertIn(ROUTE,(site/"guides/index.html").read_text())
            self.assertFalse((site/"de").exists())

if __name__ == "__main__": unittest.main()

