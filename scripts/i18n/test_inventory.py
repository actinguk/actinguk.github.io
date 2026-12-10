import tempfile
import unittest
from pathlib import Path
from xml.sax.saxutils import escape

from inventory import inventory, ORIGIN, source_path

class InventoryTest(unittest.TestCase):
    def test_read_only_inventory(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            sitemap = [
                "/guides/", "/", "/guides/", "/guides/redirect.html",
                "/guides/noindex.html", "/guides/mismatch.html", "/guides/fr.html",
                "/guides/missing.html", "/guides/symlink.html", "/privacy/",
                "/content/private.html", "/statistics/", "/guides/../guides/",
                "/guides/?test=1", "/404.html", "/fr/guides/",
            ]
            root.joinpath("sitemap.xml").write_text(
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                + "".join(f"<url><loc>{escape(ORIGIN+path)}</loc><lastmod>2026-12-10</lastmod></url>" for path in sitemap)
                + "<url><loc>https://not-actinguk.example/</loc></url></urlset>")
            for relative, route, lang, tag in (
                ("index.html", "/", "en-GB", ""),
                ("guides/index.html", "/guides/", "en", ""),
                ("guides/redirect.html", "/guides/redirect.html", "en", '<meta http-equiv="refresh">'),
                ("guides/noindex.html", "/guides/noindex.html", "en", '<meta name="Googlebot" content="noindex,follow">'),
                ("guides/mismatch.html", "/guides/", "en", ""),
                ("guides/fr.html", "/guides/fr.html", "fr", ""),
                ("guides/nonsitemap.html", "/guides/nonsitemap.html", "en", ""),
                ("content/private.html", "/content/private.html", "en", ""),
            ):
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(f'<html lang="{lang}"><head><link href="{ORIGIN+route}" rel="canonical">{tag}</head>')
            (root / "guides/symlink.html").symlink_to(root / "index.html")
            (root / "privacy").symlink_to(root / "guides")
            before = {str(p): p.stat().st_mtime_ns for p in root.rglob("*")}
            first = inventory(root)
            self.assertEqual(first, inventory(root))
            self.assertEqual(before, {str(p): p.stat().st_mtime_ns for p in root.rglob("*")})
            self.assertEqual([v["route"] for v in first["entries"]], ["/", "/guides/"])
            self.assertEqual(first["duplicates"], [ORIGIN + "/guides/"])
            self.assertEqual({v["url"].removeprefix(ORIGIN): v["reason"] for v in first["excluded"]},
                {"/guides/redirect.html": "noindex-or-redirect", "/guides/noindex.html": "noindex-or-redirect",
                 "/guides/mismatch.html": "noncanonical", "/guides/fr.html": "non-english",
                 "/guides/missing.html": "missing-file", "/guides/symlink.html": "symlink", "/privacy/": "symlink",
                 "/content/private.html": "non-public-route", "/statistics/": "non-public-route",
                 "/guides/../guides/": "non-public-route", "/guides/?test=1": "non-public-route",
                 "/404.html": "non-public-route", "/fr/guides/": "non-public-route",
                 "https://not-actinguk.example/": "non-public-route"})

    def test_suspect_routes_rejected(self):
        for path in ("//guides/", "/guides/%2e%2e/", "/guides/\\evil.html", "/index.html",
                     "/guides/.hidden/", "/guides/a.mp3", "/guides/a.html#anchor",
                     "/guides/a.html?", "/guides/a.html#", "/analytics/"):
            with self.subTest(path=path):
                self.assertIsNone(source_path(ORIGIN + path))

if __name__ == "__main__":
    unittest.main()

