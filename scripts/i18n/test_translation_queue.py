import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from translation_queue import LOCALES, make_queue, read_manifest

class TranslationQueueTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.root.joinpath("news").mkdir()
        self.path=self.root/"news/a.html"
        self.route="/news/a.html"
        self.write_page("one")
        self.sitemap([self.route])
    def write_page(self, text):
        self.path.write_text('<html lang="en-GB"><head><link rel="canonical" href="https://actinguk.com'+self.route+'"></head><body>'+text+'</body></html>',encoding="utf-8")
    def sitemap(self,routes):
        body="".join('<url><loc>https://actinguk.com'+r+'</loc><lastmod>2026-12-10</lastmod></url>' for r in routes)
        self.root.joinpath("sitemap.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+body+'</urlset>',encoding="utf-8")
    def records(self):
        digest=sha256(self.path.read_bytes()).hexdigest()
        return [
          {"route":self.route,"locale":"de","source_sha256":digest,"status":"reviewed"},
          {"route":self.route,"locale":"fr","source_sha256":digest,"status":"draft"},
          {"route":"/news/retired.html","locale":"it","source_sha256":digest,"status":"reviewed"}]
    def manifest(self, records):
        f=self.root/"manifest.json"
        f.write_text(json.dumps({"schema":1,"records":records}),encoding="utf-8")
        return f
    def test_missing_and_order(self):
        a=make_queue(self.root,{})
        self.assertEqual(a,make_queue(self.root,{}))
        self.assertEqual(a["source_pages"],1)
        self.assertEqual(a["counts"]["missing"],7)
        self.assertEqual(tuple(r["locale"] for r in a["pending"]),LOCALES)
    def test_reviewed_draft_and_retired(self):
        a=make_queue(self.root,read_manifest(self.manifest(self.records())))
        self.assertEqual(a["counts"],{"missing":5,"stale":0,"needs_review":1,"current":1})
        self.assertEqual(a["retired_records"],[{"route":"/news/retired.html","locale":"it"}])
        self.assertNotIn("de",[r["locale"] for r in a["pending"]])
    def test_content_edit_without_changed_lastmod(self):
        old=read_manifest(self.manifest(self.records()))
        self.write_page("changed")
        a=make_queue(self.root,old)
        self.assertEqual(a["counts"]["stale"],2)
        self.assertEqual(a["counts"]["current"],0)
    def test_duplicate_and_unknown_status_rejected(self):
        old=self.records()
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            read_manifest(self.manifest(old+[old[0]]))
        old[0]["status"]="auto-published"
        with self.assertRaisesRegex(ValueError,"Invalid"):
            read_manifest(self.manifest(old))
    def test_noindex_source_fails_closed(self):
        page=self.path.read_text()
        self.path.write_text(page.replace("</head>",'<meta name="robots" content="noindex"></head>'))
        with self.assertRaisesRegex(ValueError,"inventory"):
            make_queue(self.root,{})
    def test_second_new_page_queues_seven(self):
        r="/news/new.html"
        self.root.joinpath("news/new.html").write_text('<html lang="en"><head><link rel="canonical" href="https://actinguk.com'+r+'"></head></html>')
        self.sitemap([r,self.route])
        a=make_queue(self.root,{})
        self.assertEqual(a["counts"]["missing"],14)
        self.assertEqual(sum(j["route"]==r for j in a["pending"]),7)
if __name__=="__main__":
    unittest.main()
