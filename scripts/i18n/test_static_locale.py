import unittest
from pathlib import Path
from static_locale import extract,render

FIXTURE = '''<!doctype html>
<html lang="en-GB"><head>
<title>A &amp; B</title>
<meta content='A &quot;quote&quot;' name="description">
<link rel="canonical" href="https://actinguk.com/about/">
<script>const raw = "<h1>no</h1>";</script>
<style>.a { content: 'Visible only via CSS'; }</style>
</head><body><p> Before &pound;50 &#38; after <a href='/guides/?a=2&amp;b=3' title='Tip'>Role</a> tails.</p>
<img src="/hero.jpg" alt=""><button type="button" aria-label="Show more">More</button>
<input type="submit" value="Submit"><input type="hidden" value="preserve">
<svg><title>Don't touch</title></svg>
<template><p>Template text</p></template>
</body></html>
'''

class Adapter(unittest.TestCase):
    def test_extract(self):
        e=extract(FIXTURE)
        rows=[slot["source"] for slot in e["segments"].values()]
        self.assertEqual(rows,["A & B",'A "quote"',"Before £50 & after","Tip","Role","tails.","Show more","More","Submit"])
        self.assertEqual(e["warnings"],["dynamic-text-or-structured-data"])
    def test_render_preserves_tags_and_url_bytes(self):
        e=extract(FIXTURE)
        e["translations"]={k:"<translation>' & " + v["source"] for k,v in e["segments"].items()}
        s=render(FIXTURE,e,"zh-CN")
        self.assertIn('<html lang="zh-CN">',s)
        self.assertIn("href='/guides/?a=2&amp;b=3'",s)
        self.assertIn("title='&lt;translation&gt;&#x27; &amp; Tip'",s)
        self.assertIn('<script>const raw = "<h1>no</h1>";</script>',s)
        self.assertIn("<template><p>Template text</p></template>",s)
        self.assertNotIn("<translation>",s)
        self.assertIn('<img src="/hero.jpg" alt="">',s)
        self.assertIn('<input type="hidden" value="preserve">',s)
    def test_missing_and_stale(self):
        e=extract(FIXTURE)
        e["translations"]={k:v["source"] for k,v in e["segments"].items()}
        with self.assertRaisesRegex(ValueError,"revision"):render(FIXTURE+"\n",e,"uk")
        del e["translations"]["0"]
        with self.assertRaisesRegex(ValueError,"incomplete"):render(FIXTURE,e,"uk")
    def test_real_static_guide(self):
        candidates=Path("/tmp/actinguk-reserve-impl/guides").glob("*.html")
        path=next(candidates,None)
        if not path:self.skipTest("Source checkout unavailable")
        source=path.read_bytes().decode()
        e=extract(source)
        self.assertGreater(len(e["segments"]),10)
        e["translations"]={k:v["source"] for k,v in e["segments"].items()}
        out=render(source,e,"uk")
        self.assertIn('lang="uk"',out)
        self.assertIn('rel="canonical"',out)

if __name__=="__main__": unittest.main()
