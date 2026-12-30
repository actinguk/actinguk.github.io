from datetime import datetime, timezone
from pathlib import Path
import json
import tempfile
import unittest
from zoneinfo import ZoneInfo

from expire_jobs import SCRIPT, cutoff, date_cutoff, filter_page, registries, run

BODY = """<!doctype html><html><body>
<section><div class="links-grid">
<article class="tile"><h3>Before deadline</h3><a href="https://www.thisisreallynice.org/about-4">Apply</a></article>
<article class="tile" id="new" data-job-expires="2027-07-04T11:00:00Z"><h3>Summer role</h3></article>
<article class="tile" id="evergreen"><h3>Current opportunity without a deadline</h3></article>
</div></section>
<section id="productions-to-watch">
<article id="watch"><h3>Archive watch story</h3><a href="https://www.thisisreallynice.org/about-4">Source</a></article>
</section></body></html>"""

class JobsExpiryTests(unittest.TestCase):
    def test_legacy_card_at_instant_and_asset(self):
        live = filter_page(BODY, cutoff("2026-12-13T21:59:59Z"))
        self.assertIn('data-job-expires="2026-12-13T22:00:00Z"', live)
        self.assertIn("Before deadline", live)
        self.assertEqual(live.count(SCRIPT), 1)
        expired = filter_page(live, cutoff("2026-12-13T22:00:00Z"))
        self.assertNotIn("Before deadline", expired)
        self.assertIn("Archive watch story", expired)
        self.assertIn("Current opportunity without a deadline", expired)
        self.assertEqual(expired.count(SCRIPT), 1)
        self.assertEqual(filter_page(expired, cutoff("2026-12-13T23:00:00Z")), expired)

    def test_summer_local_deadline_is_exact_utc_instant(self):
        london = ZoneInfo("Europe/London")
        july_noon = datetime(2027, 7, 4, 12, 0, tzinfo=london)
        self.assertEqual(july_noon.astimezone(timezone.utc), cutoff("2027-07-04T11:00:00Z"))
        self.assertIn("Summer role", filter_page(BODY, cutoff("2027-07-04T10:59:59Z")))
        self.assertNotIn("Summer role", filter_page(BODY, july_noon))

    def test_date_only_legacy_cutoff_is_next_local_day(self):
        source = BODY.replace('id="evergreen"', 'id="rd-ulfah-dance-artists"')
        self.assertIn("Current opportunity without a deadline", filter_page(source, cutoff("2026-12-15T23:59:59Z")))
        self.assertNotIn("Current opportunity without a deadline", filter_page(source, cutoff("2026-12-16T00:00:00Z")))

    def test_bad_or_naive_clock_rejected(self):
        for invalid in ("2026-12-13", "2026-12-13T12:00:00", "2026-12-46T12:00:00Z", "", None):
            with self.assertRaises(ValueError):
                cutoff(invalid)
        with self.assertRaises(ValueError):
            filter_page(BODY, datetime(2026, 12, 13))
        for invalid in ('data-job-expires=""', 'data-job-expires'):
            with self.assertRaises(ValueError):
                filter_page(BODY.replace('data-job-expires="2027-07-04T11:00:00Z"', invalid), cutoff("2026-12-13T21:59:59Z"))

    def test_new_story_and_manual_deadlines_come_from_source_register(self):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            (work / "news").mkdir()
            (work / "content/jobs").mkdir(parents=True)
            (work / "news/editorial-index.json").write_text(json.dumps({"articles": [
              {"url":"/news/new-casting.html", "category":"Casting opportunity", "deadline":"2027-07-04",
               "applicationUrl":"https://employer.example/cast"},
              {"url":"/news/newer-casting.html","category":"Casting opportunity","deadline":"2027-07-05",
               "applicationUrl":"https://employer.example/cast"}
            ]}), encoding="utf-8")
            (work / "content/jobs/verified-casting.json").write_text(json.dumps([
                {"id":"manual-cast", "deadline":"2027-07-04", "applicationUrl":"https://example.org/cast"}
            ]), encoding="utf-8")
            source = ('<html><body><article class="tile"><h3>NEW</h3>'
                      '<a href="/fr/news/new-casting.html">Article</a><a href="https://employer.example/cast">Apply</a></article>'
                      '<article class="tile" id="manual-cast"><h3>MANUAL</h3></article>'
                      '<article class="tile"><h3>NEWER</h3><a href="/fr/news/newer-casting.html">Article</a>'
                      '<a href="https://employer.example/cast">Apply</a></article></body></html>')
            stores=registries(work)
            self.assertEqual(date_cutoff("2027-07-04"), "2027-07-04T23:00:00Z")
            live=filter_page(source, cutoff("2027-07-04T22:59:59Z"), *stores)
            closed=filter_page(live, cutoff("2027-07-04T23:00:00Z"), *stores)
            self.assertIn("<h3>NEW</h3>", live)
            self.assertIn("<h3>MANUAL</h3>", live)
            self.assertNotIn("<h3>NEW</h3>", closed)
            self.assertNotIn("<h3>MANUAL</h3>", closed)
            self.assertIn("<h3>NEWER</h3>", closed)

    def test_closing48_build_count_only_verified_open_casting_deadline(self):
        raw = '<html><body><section id="paid-opportunities"><span data-job-count-for="closing48"></span>'
        def card(kind, id_, end, marker):
            attr = (' data-job-expires="'+end+'"') if end else ''
            attr += ' data-job-closing="true"' if marker else ''
            return f'<article class="tile" id="{id_}" data-job-kind="{kind}"{attr}></article>'
        raw += card("casting","at-boundary","2027-07-06T10:00:00Z",True)
        raw += card("casting","too-far","2027-07-06T10:00:01Z",True)
        raw += card("casting","expired","2027-07-04T10:00:00Z",True)
        raw += card("job","offstage","2027-07-05T10:00:00Z",True)
        raw += card("casting","review-cutoff","2027-07-05T10:00:00Z",False)
        raw += card("casting","undated","",False)
        raw += card("casting","manual-published","",False)
        raw += '</section></body></html>'
        now=cutoff("2027-07-04T10:00:00Z")
        out=filter_page(raw,now,ids={"manual-published":date_cutoff("2027-07-04")})
        self.assertIn('data-job-count-for="closing48">2<',out)
        self.assertIn('id="manual-published" data-job-kind="casting" data-job-expires="2027-07-04T23:00:00Z" data-job-closing="true"',out)
        self.assertNotIn('id="expired"',out)
        self.assertIn('id="undated"',out)
        self.assertEqual(filter_page(out,now),out)
        # Both UTC and local clocks describe the same real instant, including BST.
        local=now.astimezone(ZoneInfo("Europe/London"))
        self.assertEqual(filter_page(raw,local,ids={"manual-published":date_cutoff("2027-07-04")}),out)

    def test_updates_every_edition_but_not_unrelated_routes(self):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            routes = [Path("casting-opportunities/index.html"), *(
                Path(x)/"casting-opportunities/index.html" for x in ("de","fr","es","ko","zh-cn","ja","it","uk")
            )]
            for route in [*routes, Path("news/retained.html")]:
                p = work / route
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(BODY, encoding="utf-8")
            self.assertEqual(run(work, cutoff("2026-12-13T22:00:00Z")), 9)
            self.assertIn("Before deadline", (work / "news/retained.html").read_text())
            for route in routes:
                self.assertNotIn("Before deadline", (work / route).read_text())
