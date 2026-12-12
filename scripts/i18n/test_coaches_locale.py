from html import escape
import json
from pathlib import Path
import unittest

from coaches_locale import Directory, SCRIPT, LOCALE_SCRIPT, digest, render
from language_navigation import localize_anchors, avail_page
from static_locale import extract


class TestCoachIndex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[2]
        cls.source = (root / "coaches.html").read_text(encoding="utf-8")
        cls.script = (root / "assets/coaches.js").read_text(encoding="utf-8")
        extracted = extract(cls.source)
        cls.pack = dict(schema=1, route="/coaches.html", locale="fr", reviewed=True,
            source_sha256=extracted["source_sha256"], script_sha256=digest(cls.script),
            count="{shown} sur {total} coachs",
            translations={k: row["source"] for k, row in extracted["segments"].items()})

    def test_render_preserves_card_order_links_names_assets_dates(self):
        raw = Directory(self.source)
        localized = render(self.source, self.script, self.pack, "fr")
        out = Directory(localized)
        self.assertEqual(len(raw.validate()), 39)
        self.assertEqual(raw.validate(), out.validate())
        self.assertEqual((raw.cards, raw.groups, raw.assets, raw.times), (out.cards, out.groups, out.assets, out.times))
        self.assertIn(LOCALE_SCRIPT, localized)
        self.assertNotIn(SCRIPT, localized)
        self.assertNotIn('application/ld+json', localized)
        self.assertIn('data-coach-count="' + escape(self.pack["count"], quote=True) + '"', localized)

    def test_source_script_and_completeness_staleness_fail_closed(self):
        for source, script, pack, msg in [
            (self.source+"\n", self.script, self.pack, "source revision"),
            (self.source, self.script+"\n", self.pack, "filter source revision"),
            (self.source, self.script, dict(self.pack, translations={}), "incomplete"),
            (self.source, self.script, dict(self.pack, reviewed=False), "unreviewed"),
            (self.source, self.script, dict(self.pack, count="{shown}"), "count template"),
        ]:
            with self.subTest(msg=msg), self.assertRaisesRegex(ValueError, msg):
                render(source, script, pack, "fr")

    def test_wrong_grouping_or_coach_route_rejected_even_if_pair_rehashed(self):
        for bad in [
            self.source.replace('data-kind="screen"', 'data-kind="craft"', 1),
            self.source.replace('href="https://actinguk.com/coaches/mel-churcher.html"', 'href="/news/"', 1),
            self.source.replace('id="coach-count"', 'id="coach-removed"', 1),
        ]:
            with self.assertRaises(ValueError):
                render(bad, self.script, dict(self.pack, source_sha256=digest(bad)), "fr")

    def test_absolute_profile_links_follow_locale_availability_not_english(self):
        html = render(self.source, self.script, self.pack, "fr")
        manifest = Directory(html).validate()
        html = localize_anchors(html, "/coaches.html", "fr", {*manifest, "/coaches.html"})
        for path in manifest:
            self.assertEqual(html.count(f'href="/fr{path}"'), 2)
            notice = avail_page("fr", "fr", set(), {}, unavailable=True, original=path)
            self.assertIn('content="noindex,follow"', notice)
            self.assertIn(f'href="{path}" data-reading-original', notice)


if __name__ == "__main__":
    unittest.main()
