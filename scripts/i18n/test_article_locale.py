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

    def test_indented_takeaway_is_extracted_and_localized(self):
        import hashlib
        snippet = ('\n  <aside class="actor-takeaway">\n    '
                   '<h2>What this means for actors</h2>\n    '
                   '<p>Test the formatted takeaway.</p>\n  </aside>')
        source=self.source.replace('<div class="sources">',snippet+'<div class="sources">',1)
        self.assertNotEqual(source,self.source)
        self.assertEqual(extract(source,self.route)['takeaway'],'Test the formatted takeaway.')
        pack=deepcopy(self.pack)
        pack['source_sha256']=hashlib.sha256(source.encode()).hexdigest()
        for locale in LOCALES:
            pack['translations'][locale]['takeaway']='Fully localized test takeaway.'
        result=render(source,self.route,pack,'de')
        self.assertEqual(extract(result,self.route)['takeaway'],'Fully localized test takeaway.')
        self.assertIn('Was das für Schauspielschaffende bedeutet',result)
        self.assertNotIn('Test the formatted takeaway.',result)
        pack['translations']['de']['takeaway']=None
        with self.assertRaisesRegex(ValueError,"structure"):
            render(source,self.route,pack,'de')


class RegionalAccentArticleTest(unittest.TestCase):
    def setUp(self):
        from article_locale import REGIONAL_ROUTE
        self.route=REGIONAL_ROUTE
        root=Path(__file__).resolve().parents[2]
        self.source=(root/self.route[1:]).read_text()
        self.pack=json.loads((Path(__file__).parent/'reviewed/british-regional-accents-acting-dialect-ai.json').read_text())

    def test_regional_headings_and_references_remain_aligned(self):
        from article_locale import REGIONAL_BLOCK, regional_segments
        before=extract(self.source,self.route)
        for locale in LOCALES:
            result=render(self.source,self.route,self.pack,locale)
            after=extract(result,self.route)
            self.assertEqual(after['links'],before['links'])
            self.assertEqual(after['paragraphs'],self.pack['translations'][locale]['paragraphs'])
            self.assertEqual(result.count('<h2>'),6)
            self.assertEqual(result.count('class="voice-reference"'),20)
            self.assertEqual(len(regional_segments(REGIONAL_BLOCK.search(result)[2])),31)
            self.assertIn('https://actinguk.com/'+locale+self.route,result)
            self.assertIn('"@type": "NewsArticle"',result)

    def test_regional_moved_or_missing_reference_holds_translation(self):
        bad=deepcopy(self.pack)
        bad['translations']['de']['paragraphs'][2]=bad['translations']['de']['paragraphs'][2].replace('[1]','[2]')
        with self.assertRaisesRegex(ValueError,'reference order'):
            render(self.source,self.route,bad,'de')
