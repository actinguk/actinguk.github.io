import copy
import datetime as dt
import unittest
from voice_agencies import LABELS, transform, validate

PAGE='<html><section class="voice-section voice-panel" id="agencies" aria-labelledby="agencies-title"><span>05</span><h2 id="agencies-title">Voice agencies</h2><p>Old placeholder</p><a href="https://example.com/advice">Advice</a></section></body></html>'
TODAY=dt.datetime.now(dt.timezone.utc).date().isoformat()
def record(i=1,**extras):
    row={'id':f'example-{i}','name':f'Agency {i}','region':'uk','country':'GB','location':'London','website':f'https://example{i}.com/','applicationUrl':f'https://example{i}.com/apply','status':'open','summary':{lang:f'Copy & text {lang}' for lang in LABELS},'verifiedOn':TODAY,'specialisms':['commercial','audio-drama']}
    row.update(extras)
    return row
def data(*rows):return {'checked':TODAY,'records':list(rows)}

class AgencyTests(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(len(LABELS),9)
        self.assertTrue(all(len(x)==31 for x in LABELS.values()))
    def test_every_edition(self):
        d=data(record(),record(2,region='north-america',country='US',status='closed',applicationUrl='https://example2.com/policy'))
        validate(d)
        for lang in LABELS:
            out=transform(PAGE,d,lang,lambda d,l:d)
            self.assertNotIn('Old placeholder',out)
            self.assertIn('https://example.com/advice',out)
            self.assertIn(f'Copy &amp; text {lang}',out)
            self.assertEqual(out.count('class="voice-agency-card"'),2)
            self.assertIn('data-agency-filters hidden',out)
            self.assertIn('aria-controls="voice-agency-grid"',out)
            self.assertIn('data-agency-filter="specialisms"',out)
            self.assertIn('data-agency-specialisms="commercial audio-drama"',out)
            self.assertIn(LABELS[lang][9],out)
            self.assertEqual(out.count('src="/assets/voice-agencies.js"'),1)
            self.assertNotIn('class="voice-agency-card" hidden',out)
            with self.assertRaises(ValueError):transform(out,d,lang,lambda d,l:d)
    def test_fail_invalid(self):
        for row in [record(applicationUrl=None), record(website='javascript:alert(1)'),record(website='https://1.2.3.4'),record(summary={'en':'Only English'}),record(summary={l:'x@example.com' for l in LABELS}),record(specialisms=['unverified']),record(country='US')]:
            with self.subTest(row=row),self.assertRaises(ValueError):validate(data(row))
        for rows in [(record(),record()),(record(),record(2,name=' Agency 1 ')),(record(),record(2,website='https://www.example1.com'))]:
            with self.assertRaises(ValueError):validate(data(*rows))
    def test_unknown_without_submission(self):
        d=data(record(status='unknown',applicationUrl=None,specialisms=[]))
        validate(d)
        out=transform(PAGE,d,'en',lambda d,l:d)
        self.assertNotIn(LABELS['en'][8],out)
        self.assertIn(LABELS['en'][20],out)
    def test_unavailable_locale(self):
        d=data(record())
        self.assertIsNone(transform('<meta name="robots" content="noindex">',d,'ja',lambda d,l:d))
        with self.assertRaises(ValueError):transform('<html/>',d,'en',lambda d,l:d)
if __name__=='__main__':unittest.main()
