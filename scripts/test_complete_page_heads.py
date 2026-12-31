from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import unittest
from complete_page_heads import BASE, HEAD, HeadParser, complete, apply, nodes

def html(rel, lang="en-GB", title="Casting and theatre jobs", article=False, held=False, schema=None):
    canonical=BASE+"/"+(rel[:-10] if rel.endswith("index.html") else rel)
    sd='<script type="application/ld+json">'+json.dumps(schema)+'</script>' if schema else ''
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} | Acting UK</title>'
            f'<meta name="description" content="Reviewed details for {title}.">'
            f'<link rel="canonical" href="{canonical}"><meta name="robots" content="{"noindex,follow" if held else "index,follow"}">'
            + ('<meta property="og:type" content="article">' if article else '') + sd +
            '<script src="/assets/existing.js" defer></script><style>p{color:red}</style>'
            '</head><body><main><h1>'+title+'</h1><p>Unchanged  text.</p></main><script>window.x =  1;</script></body></html>\n')

def parse(raw):
    return HeadParser(raw[:HEAD.search(raw).end()])

class PageHeads(unittest.TestCase):
    def test_indexable_jobs_uses_collection_not_jobposting(self):
        rel="casting-opportunities/index.html"; raw=html(rel)
        out=complete(rel,raw,parse(raw),{})
        parsed=parse(out)
        self.assertEqual(parsed.get("og:url"),BASE+"/casting-opportunities/")
        self.assertEqual(parsed.get("og:locale"),"en_GB")
        self.assertEqual(parsed.get("twitter:image"),BASE+"/favicon-512.png")
        self.assertEqual(parsed.schemas[0]["@type"],"CollectionPage")
        self.assertNotIn('"JobPosting"',out)
        self.assertEqual(out.split("</head>",1)[1],raw.split("</head>",1)[1])
        self.assertIn('<script src="/assets/existing.js" defer></script>',out)
        self.assertEqual(out,complete(rel,out,parsed,{}))
        self.assertIn("max-image-preview:large",parsed.get("robots"))
    def test_translation_carries_english_article_date_and_local_text(self):
        en="news/example.html"; fr="fr/news/example.html"
        source=html(en,title="English original",article=True,schema={
            "@context":"https://schema.org","@type":"NewsArticle","headline":"English original",
            "datePublished":"2026-12-31","dateModified":"2026-12-31",
            "author":{"@type":"Organization","name":"Acting UK"}})
        translated=html(fr,lang="fr",title="Une annonce vérifiée",article=True)
        out=complete(fr,translated,parse(translated),{en:parse(source)})
        h=parse(out);schema=h.schemas[0]
        self.assertEqual(schema["@type"],"NewsArticle")
        self.assertEqual(schema["headline"],"Une annonce vérifiée")
        self.assertEqual(schema["datePublished"],"2026-12-31")
        self.assertEqual(schema["url"],BASE+"/fr/news/example.html")
        self.assertEqual(schema["inLanguage"],"fr")
        self.assertEqual(h.get("og:locale"),"fr_FR")
        self.assertEqual(out,complete(fr,out,h,{en:parse(source)}))
    def test_held_not_rewritten(self):
        rel="fr/available/index.html";raw=html(rel,lang="fr",held=True)
        self.assertEqual(complete(rel,raw,parse(raw),{}),raw)
    def test_preserve_stricter_preview_rules(self):
        rel="index.html";raw=html(rel).replace("index,follow","index,follow,nosnippet,max-image-preview:none")
        out=complete(rel,raw,parse(raw),{})
        self.assertEqual(parse(out).get("robots"),"index,follow,nosnippet,max-image-preview:none")
    def test_site_translation_sitemap(self):
        with TemporaryDirectory() as temp:
            site=Path(temp);(site/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: https://actinguk.com/sitemap.xml\n")
            for rel,lang,held in [("index.html","en-GB",False),("es/index.html","es",False),("es/available/index.html","es",True)]:
                p=site/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(html(rel,lang,held=held))
            (site/"sitemap.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://actinguk.com/</loc></url></urlset>')
            apply(site);apply(site,check=True)
            sitemap=(site/"languages-sitemap.xml").read_text()
            self.assertIn(BASE+"/es/",sitemap);self.assertNotIn("/available/",sitemap)
            self.assertIn("Sitemap: https://actinguk.com/sitemap.xml",(site/"robots.txt").read_text())
            self.assertIn("Sitemap: https://actinguk.com/languages-sitemap.xml",(site/"robots.txt").read_text())
    def test_wrong_canonical_rejected(self):
        raw=html("index.html").replace('<link rel="canonical" href="https://actinguk.com/">','<link rel="canonical" href="https://actinguk.com/other/">')
        with self.assertRaises(ValueError):complete("index.html",raw,parse(raw),{})
    def test_schema_profile_uses_webpage_without_unverified_news_claim(self):
        rel="de/coaches/profile.html";raw=html(rel,lang="de",article=True)
        en=html("coaches/profile.html",schema={"@type":"WebPage","@context":"https://schema.org"})
        out=complete(rel,raw,parse(raw),{"coaches/profile.html":parse(en)})
        self.assertEqual(parse(out).schemas[0]["@type"],"WebPage")

if __name__=="__main__":unittest.main()
