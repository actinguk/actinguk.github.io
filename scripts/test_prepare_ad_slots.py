import unittest
from pathlib import Path
from prepare_ad_slots import transform, MARKER_RE
class Test(unittest.TestCase):
    def test_article(self):
        raw='<html><main><article><div class="hero"><p>Hero intro not body</p></div><div class="content"><p>First complete editorial paragraph.</p><p>Second <em>full</em> editorial paragraph.</p><p>Third editorial paragraph.</p></div></article></main></html>'
        for path in ('news/example.html','de/guides/example.html','ja/news/example.html'):
            out,kind=transform(raw,Path(path));self.assertEqual(kind,'paragraph-2');self.assertIn('paragraph.</p><!-- actinguk-ad-slot: paragraph-2; state=disabled --><p>Third',out);self.assertEqual(MARKER_RE.sub('',out),raw);self.assertEqual(transform(out,Path(path))[0],out)
    def test_index(self):
        raw='<main><div id="top"><section id="news"><p>News</p></section><section id="other">Other</section></div></main>'
        out,kind=transform(raw,Path('fr/index.html')); self.assertEqual(kind,'section-boundary');self.assertIn('</section><!-- actinguk-ad-slot: section-boundary; state=disabled --><section',out)
    def test_exclusions(self):
        raw='<main><p>Privacy</p></main>'
        for path in ('privacy/index.html','de/contact/index.html','statistics/index.html','share-your-news/index.html','404.html'):
            self.assertEqual(transform(raw,Path(path))[0],raw)
        marked='<meta name="robots" content="noindex, follow">'+raw;self.assertEqual(transform(marked,Path('news/held.html'))[0],marked)
    def test_unknown(self):
        raw='<html><main><p>Content</p></main></html>';out,kind=transform(raw,Path('new.html'));self.assertEqual(kind,'review-required');self.assertEqual(MARKER_RE.sub('',out),raw)
    def test_no_main(self):
        raw='<html><body>No main</body></html>';self.assertEqual(transform(raw,Path('new.html')),(raw,'missing-main'))
    def test_job_page(self):
        raw='<main><section class="hero">Hero</section><section id="paid-opportunities"><article><p>Job</p></article></section><section id="join-a-company">More</section></main>';out,kind=transform(raw,Path('casting-opportunities/index.html'));self.assertEqual(kind,'section-boundary');self.assertIn('</article></section><!-- actinguk-ad-slot:',out)
if __name__=='__main__':unittest.main()
