from copy import deepcopy
import json
from pathlib import Path
import os
import unittest
from article_locale import extract, render, LOCALES

class ArticleTest(unittest.TestCase):
    def setUp(self):
        self.pack=json.loads((Path(__file__).parent/'reviewed/glasgow-film-festival-2027-salvation-fight-me-galas.json').read_text())
        self.route=self.pack['route']
        self.source=(Path(os.environ.get("I18N_SOURCE",Path(__file__).resolve().parents[2]))/self.route[1:]).read_text()
    def test_all_locales_preserve_exact_links(self):
        before=extract(self.source,self.route)
        for locale in LOCALES:
            result=render(self.source,self.route,self.pack,locale)
            after=extract(result,self.route)
            self.assertEqual(after['links'],before['links'])
            self.assertEqual(len(after['paragraphs']),len(before['paragraphs']))
            self.assertEqual(after['title'],self.pack['translations'][locale]['title'])
            self.assertNotIn('<audio',result)
    def test_source_change_fails_closed(self):
        with self.assertRaisesRegex(ValueError,"version"):
            render(self.source+"\n",self.route,self.pack,"de")
    def test_missing_locale_or_paragraph_fails_closed(self):
        bad=deepcopy(self.pack);del bad['translations']['ko']
        with self.assertRaisesRegex(ValueError,"configured language"):
            render(self.source,self.route,bad,"de")
        bad=deepcopy(self.pack);bad['translations']['de']['paragraphs'].pop()
        with self.assertRaisesRegex(ValueError,"paragraph"):
            render(self.source,self.route,bad,"de")
    def test_markup_in_translation_is_escaped(self):
        test=deepcopy(self.pack);test['translations']['de']['paragraphs'][0]="<script>not executable</script>"
        out=render(self.source,self.route,test,"de")
        self.assertIn("&lt;script&gt;not executable",out)
        self.assertNotIn("<script>not executable",out)
