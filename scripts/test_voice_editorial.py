"""Voice editorial template/translation/overlay regression tests."""
import copy,json,re,tempfile,unittest
from pathlib import Path
from voice_editorial import LABELS,validate,html_page,extract,render,overlay

LANGS={"en":"en-GB",**{l:l for l in LABELS if l!="en"}}
def fixture():
    rows=[]
    for i,category in enumerate(("craft","craft","rights","history")):
        r={"slug":f"fixture-{i}","category":category,"title":f"English article {i}","description":"Useful English introduction","sections":[{"heading":f"Section {j}","paragraphs":["Original paragraph text","One more paragraph"]} for j in range(3)],"sources":[{"url":"https://example.org/source","support":"Example only"},{"url":"https://example.com/source","support":"Example only"}],"references":{"0:1":[0,1]},"locales":{}}
        for locale in LABELS:
            if locale!="en":
                r["locales"][locale]={"title":f"{locale} article {i}","description":f"{locale} summary","sections":[{"heading":f"{locale} head {j}","paragraphs":[f"{locale} p1",f"{locale} p2"]} for j in range(3)]}
        rows.append(r)
    return {"date":"2026-12-27","records":rows}
class VoiceEditorialTest(unittest.TestCase):
    def test_exact_locked_translation_and_references(self):
        data=fixture();validate(data,Path("."))
        for r in data["records"]:
            en=html_page(r,"en",data["date"],LANGS)
            raw=extract(en)
            self.assertEqual(en.count('class="voice-reference"'),2)
            self.assertIn('aria-label="Source 1"',en)
            for locale in LABELS:
                if locale=="en":continue
                local=extract(html_page(r,locale,data["date"],LANGS))
                pack={"schema":1,"source_sha256":raw["source_sha256"],"translations":{k:v["source"] for k,v in local["segments"].items()}}
                out=render(en,pack,locale)
                self.assertIn(r["locales"][locale]["title"],out)
                self.assertEqual(out.count('class="voice-reference"'),2)
                self.assertIn('href="https://example.org/source"',out)
    def test_reject_incomplete_or_invalid_data(self):
        d=fixture();d["records"][0]["references"]={"0:1":[99]}
        with self.assertRaises(ValueError):validate(d,Path("."))
        d=fixture();del d["records"][0]["locales"]["de"]
        with self.assertRaises(ValueError):validate(d,Path("."))
    def test_overlay_uses_local_canonical_pages_and_keeps_existing(self):
        d=fixture()
        with tempfile.TemporaryDirectory() as td:
            site=Path(td)
            for locale in LABELS:
                prefix="" if locale=="en" else "/"+locale
                folder=site/(prefix+"/voice-acting-jobs").lstrip("/")
                folder.mkdir(parents=True)
                hub=folder/"index.html"
                hub.write_text('<html><head><meta name="robots" content="index,follow"></head><body><section id="jobs">7 paid jobs</section><section id="craft">craft original</section><section id="rights">rights original</section><section id="history">history original</section><section id="agencies">46 agencies</section></body></html>')
                for r in d["records"]:
                    route=prefix+"/voice-acting-jobs/"+r["slug"]+".html"
                    p=site/route.lstrip("/")
                    raw=html_page(r,locale,d["date"],LANGS)
                    raw=raw.replace('https://actinguk.com/voice-acting-jobs/'+r['slug']+'.html','https://actinguk.com'+route)
                    if locale!="en":raw=re.sub(r'<script type="application/ld\+json">.*?</script>',"",raw,flags=re.S)
                    p.write_text(raw)
            overlay(site,d)
            for locale in LABELS:
                prefix="" if locale=="en" else "/"+locale
                raw=(site/(prefix+"/voice-acting-jobs/index.html").lstrip("/")).read_text()
                self.assertEqual(raw.count('class="voice-editorial-card"'),4)
                self.assertIn('46 agencies',raw);self.assertIn('7 paid jobs',raw)
                self.assertIn('href="'+prefix+'/voice-acting-jobs/fixture-0.html"',raw)
                article=(site/(prefix+"/voice-acting-jobs/fixture-0.html").lstrip("/")).read_text()
                graph=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',article,re.S)[1])["@graph"]
                self.assertEqual(graph[0]["url"],"https://actinguk.com"+prefix+"/voice-acting-jobs/fixture-0.html")
                self.assertEqual(graph[1]["itemListElement"][1]["item"],"https://actinguk.com"+prefix+"/voice-acting-jobs/")
            with self.assertRaises(ValueError):overlay(site,d)
if __name__=="__main__":unittest.main()
