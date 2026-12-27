"""Voice narration regression tests; no network or model required."""
import datetime as dt
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import build_audio
from voice_audio import VOICE_ROUTES, supported_route, eligible_route, localized_players, LABELS
from bs4 import BeautifulSoup

OLD=dt.date(2026,12,27)
TODAY=dt.date(2026,12,29)
ARTICLE='''<!doctype html><html lang="en-GB"><head><title>Test article</title></head>
<body><main><article><div class="hero"><h1>Title {title}</h1><time datetime="2026-12-27">27th December</time><p class="lead">Intro.</p></div><div class="content"><h2>Subheading</h2><p>Article text.<sup class="voice-reference"><a href="https://example.org" aria-label="Source 1">1</a></sup></p></div></article></main></body></html>'''

class VoiceAudioTests(unittest.TestCase):
    def test_allowlist_and_retry(self):
        self.assertEqual(len(VOICE_ROUTES),4)
        for route in VOICE_ROUTES:
            self.assertTrue(supported_route(route))
            self.assertTrue(eligible_route(route,OLD,TODAY,{}))
            self.assertFalse(eligible_route(route,TODAY+dt.timedelta(days=1),TODAY,{}))
        for route in ("/voice-acting-jobs/","/voice-acting-jobs/index.html","/voice-acting-jobs/not-a-feature.html","/fr"+next(iter(VOICE_ROUTES))):
            self.assertFalse(supported_route(route))
            self.assertFalse(eligible_route(route,TODAY,TODAY,{}))
        self.assertFalse(eligible_route("/news/old.html",OLD,TODAY,{}))
        self.assertTrue(eligible_route("/news/old.html",OLD,TODAY,{"/news/old.html":{}}))
    def test_citations_kept_in_html_not_spoken(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test.html";p.write_text(ARTICLE.format(title="test"))
            soup,_,_,parts=build_audio.extract(p,voice_editorial=True)
            self.assertEqual(parts[-1],"Article text.")
            self.assertEqual(soup.select_one(".voice-reference").get_text(),"1")
            self.assertEqual(build_audio.extract(p)[3][-1],"Article text. 1")
    def test_preserve_old_mp3_retry_and_translate(self):
        with tempfile.TemporaryDirectory() as tmp:
            site=Path(tmp)/"site"
            def put(route,content):
                p=site/route.lstrip("/");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content)
            routes=sorted(VOICE_ROUTES)
            news="/news/older.html"
            for route in [news,*routes,"/voice-acting-jobs/index.html","/voice-acting-jobs/other.html"]:
                put(route,ARTICLE.format(title=route))
            for locale in LABELS:
                for route in routes:put("/"+locale+route,ARTICLE.format(title=route+" "+locale))
            history={"audio":"/assets/audio/"+"b"*64+".mp3","bytes":3}
            prior_news={"article":news,"audio":"/assets/audio/"+"a"*64+".mp3","published":OLD.isoformat(),"duration_seconds":5,"bytes":3,"ordinal_policy":build_audio.ORDINAL_POLICY,"audio_history":[history]}
            prior_voice={"article":routes[0],"audio":"/assets/audio/"+"c"*64+".mp3","published":OLD.isoformat(),"duration_seconds":5,"bytes":3,"ordinal_policy":build_audio.ORDINAL_POLICY}
            requests=[]
            def fake_fetch(request,**kwargs):
                requests.append(request.full_url)
                if request.full_url.endswith("/manifest.json"):return io.BytesIO(json.dumps({"articles":[prior_news,prior_voice]}).encode())
                return io.BytesIO(b"mp3")
            def fake_render(pipeline,parts,target):
                self.assertEqual(parts[-1],"Article text.")
                self.assertTrue(parts[0].endswith(".html"));target.write_bytes(b"new")
            class Formatted:
                def __init__(self,value):self.stdout=value
            with (patch("sys.argv",["build_audio.py","--site",str(site),"--cache",str(Path(tmp)/"cache"),"--today",TODAY.isoformat()]),
                  patch.object(build_audio.urllib.request,"urlopen",fake_fetch),
                  patch.object(build_audio,"duration",return_value=5.0),
                  patch.object(build_audio,"engine",return_value=object()) as engine,
                  patch.object(build_audio,"render",side_effect=fake_render) as synth,
                  patch.object(build_audio.subprocess,"run",side_effect=lambda args,*,input,**kw:Formatted(input))):
                build_audio.main()
                self.assertEqual(synth.call_count,3)
                engine.assert_called_once()
            manifest=json.loads((site/"assets/audio/manifest.json").read_text())
            rows={r["article"]:r for r in manifest["articles"]}
            self.assertEqual(set(rows),{news,*routes})
            self.assertEqual(rows[news],prior_news)
            self.assertEqual(rows[routes[0]],prior_voice)
            for row in (prior_news,prior_voice,history):
                self.assertEqual((site/row["audio"].lstrip("/")).read_bytes(),b"mp3")
            for route in routes:
                page=BeautifulSoup((site/route.lstrip("/")).read_text(),"html.parser")
                self.assertEqual(page.select_one(".voice-reference").get_text(),"1")
                self.assertEqual(page.select_one(".voice-audio-language").get_text(),"English narration (AI)")
            self.assertEqual(localized_players(site),32)
            self.assertEqual(localized_players(site),0)
            for locale in LABELS:
                for route in routes:
                    page=BeautifulSoup((site/(locale+route)).read_text(),"html.parser")
                    self.assertEqual(page.select_one(".voice-english-audio source")["src"],rows[route]["audio"])
                    self.assertIn(LABELS[locale][0],page.select_one(".voice-audio-language").get_text())
            self.assertNotIn("article-audio",(site/"voice-acting-jobs/index.html").read_text())

if __name__=="__main__":unittest.main()
