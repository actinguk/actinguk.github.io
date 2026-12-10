import re, unittest
from pathlib import Path
from jobs_locale import extract, render, key

SOURCE=Path('/tmp/actinguk-reserve-impl/casting-opportunities/index.html').read_text()
UI={
"UK Casting & Theatre Jobs":"Кастинги та робота в британському театрі",
"Current verified casting calls":"Відкриті перевірені кастинги",
"Productions to watch":"Проєкти, за якими варто стежити",
"Theatre industry jobs":"Робота в театральній індустрії",
"Official application":"Офіційна заявка",
"Skip to content":"Перейти до вмісту"
}
def pack(src=SOURCE):
    m=extract(src)
    return {"schema":1,"route":m["route"],"source_sha256":m["source_sha256"],"locale":"uk","reviewed":True,
            "translations":{k:UI.get(v["english"],v["english"]) for k,v in m["fields"].items()}}
class Jobs(unittest.TestCase):
    def test_official_links_no_rewriting_and_group_boundaries(self):
        out=render(SOURCE,pack())
        # canonical is the only generated destination; data and mailto untouched.
        def hrefs(s):return re.findall(r'<a\b[^>]*?\bhref="([^"]*)"',s)
        self.assertEqual(hrefs(SOURCE),hrefs(out))
        for token in ('id="industry-jobs"','id="productions-to-watch"','<time datetime="2026-12-10">'):
            self.assertEqual(out.count(token),SOURCE.count(token))
        self.assertIn('<html lang="uk">',out)
        self.assertIn('https://actinguk.com/uk/casting-opportunities/',out)
        self.assertIn(UI["Productions to watch"],out)
        self.assertIn('Casting',SOURCE)
    def test_source_and_coverage_fail_closed(self):
        p=pack()
        with self.assertRaisesRegex(ValueError,"source changed"):render(SOURCE.replace("£30,200","£31,200"),p)
        p['translations'].pop(next(iter(p['translations'])))
        with self.assertRaisesRegex(ValueError,"every current"):render(SOURCE,p)
        p=pack()
        p['reviewed']=False
        with self.assertRaisesRegex(ValueError,"reviewed"):render(SOURCE,p)
    def test_replacement_markup_escaped(self):
        p=pack()
        p["translations"][key("Productions to watch")]="<script>alert('test')</script>"
        out=render(SOURCE,p)
        self.assertIn("&lt;script&gt;",out)
        self.assertNotIn("<script>alert",out)
    def test_amounts_are_not_silently_changed(self):
        p=pack()
        k=next(k for k,s in p["translations"].items() if "£30,200" in s)
        p["translations"][k]=p["translations"][k].replace("£30,200","£302.00")
        with self.assertRaisesRegex(ValueError,"pounds changed"):render(SOURCE,p)
if __name__=="__main__":unittest.main()
