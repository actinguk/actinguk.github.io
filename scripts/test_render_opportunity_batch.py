import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location("opportunity_batch",Path(__file__).with_name("render-opportunity-batch.py"))
app=importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)

class CompactJobsTests(unittest.TestCase):
    def setUp(self):
        self.r={"kind":"job","id":"example-sound","title":"Sound <Assistant>","organization":"Theatre & Co.","location":"London",
                "summary":"The role pays £625 a week.", "url":"https://example.org/opening?a=1&b=2","date":"2027-06-08","time":"12:00"}
        self.doc='<html lang="en-GB"><head></head><body><main><section class="hero"></section><section class="section"><h2>Auditions</h2></section><section id="productions-to-watch"></section><section id="industry-jobs"></section></main></body></html>'
    def test_exact_local_time_in_summer(self):
        self.assertEqual(app.expire(self.r,"2026-12-13"),("2027-06-08T11:00:00Z","deadline"))
        self.r["time"]=None
        self.assertEqual(app.expire(self.r,"2026-12-13"),("2027-06-08T23:00:00Z","deadline"))
    def test_death_note_salary_band_not_truncated(self):
        for key in ("death-note-barbican-head-sound-2027","death-note-barbican-head-wham-2027","death-note-barbican-head-video-2027"):
            self.r.update(id=key, summary="£50k+ salary band advertised.")
            for locale in app.LOCAL:
                self.assertEqual(app.pay_label(self.r,locale),"£50,000+")
    def test_no_link_in_compact_summary(self):
        out=app.render_card(self.r,"en",{},{},"2026-12-13")
        summary, detail=out.split("</summary>",1)
        self.assertIn("Sound &lt;Assistant&gt;",summary)
        self.assertIn("£625 / week",summary)
        self.assertNotIn("href=",summary)
        self.assertIn('href="https://example.org/opening?a=1&amp;b=2"',detail)
    def test_preserves_original_photo_and_source(self):
        orig='<h3>Approved title</h3><figure><img src="/assets/original.jpg"></figure><p><a href="https://example.org/original">Application</a></p>'
        out=app.render_card(self.r,"en",{},{},"2026-12-13",orig)
        self.assertIn("Approved title",out)
        self.assertIn('src="/assets/original.jpg"',out)
        self.assertIn('class="opportunity-apply" href="https://example.org/original"',out)
    def test_editorial_cards_preserve_source_critical_details(self):
        original='<h3>Editorial title</h3><p>Editorial context.</p><p><a href="https://example.org/opening">Apply</a></p>'
        r=dict(self.r,id="talent-talks-biscuit-host-45954",summary="Eligibility and commission terms.",added="2026-12-27")
        en=app.render_card(r,"en",{},{},"2026-12-30",original)
        self.assertIn("Editorial context.",en)
        self.assertIn("Eligibility and commission terms.",en)
        self.assertIn('datetime="2026-12-27"',en)
        fr=app.render_card(r,"fr",{},{r["id"]:"Conditions et commission."},"2026-12-30",original)
        self.assertIn("Conditions et commission.",fr)
        r["id"]="camden-stages-of-change-producer"
        en=app.render_card(r,"en",{},{},"2026-12-30",original)
        self.assertIn("midnight wording is ambiguous",en)
        self.assertIn("Editorial context.",en)
    def test_locale_details_and_local_money_unit(self):
        out=app.render_card(self.r,"fr",{"example-sound":"Régie son"},{"example-sound":"£625 par semaine."},"2026-12-13")
        self.assertIn("Régie son",out)
        self.assertIn("£625 / semaine",out)
        self.assertIn("£625 par semaine.",out)
        self.assertNotIn("The role pays",out)
    def test_does_not_resurface_closed_or_unlisted_legacy_record(self):
        data={"checked":"2026-12-13","records":[self.r]}
        out=app.transform(self.doc,data,"en",{},{}, "2027-06-08T11:00:00Z")
        self.assertNotIn('id="example-sound"',out)
        self.assertIn('id="paid-opportunities"',out)
        self.assertIn('id="current-auditions"',out)
    def test_paid_cards_share_one_top_board_and_participation_stays_separate(self):
        records=[self.r,dict(self.r,id="new-audition",kind="casting"),dict(self.r,id="new-troupe",kind="participation")]
        out=app.transform(self.doc,{"checked":"2026-12-13","records":records},"en",{},{}, "2026-12-13T15:00:00Z")
        board=out.split('id="paid-opportunity-grid"',1)[1].split('</section>',1)[0]
        self.assertIn('id="new-audition"',board)
        self.assertIn('id="example-sound"',board)
        self.assertNotIn('id="new-troupe"',board)
        self.assertIn('aria-pressed="true" aria-controls="paid-opportunity-grid"',out)
        self.assertLess(out.index('id="paid-opportunities"'),out.index('id="join-a-company"'))
        self.assertLess(out.index('id="join-a-company"'),out.index('id="productions-to-watch"'))
    def test_heading_and_every_filter_has_localized_count_separator(self):
        for locale in app.LOCAL:
            with self.subTest(locale=locale):
                out=app.transform(self.doc,{"checked":"2026-12-13","records":[]},locale,{},{}, "2026-12-13T15:00:00Z")
                sep="：" if locale in {"ja","zh-cn"} else "&thinsp;:&nbsp;" if locale=="fr" else ":&nbsp;"
                self.assertEqual(out.count(sep+'<span data-job-count-for='),4)
                self.assertIn('data-job-filter="closing48" aria-pressed="false"',out)
                self.assertIn(sep+'<span class="opportunity-total" data-job-count-for=',out)
    def test_only_real_casting_application_deadlines_are_marked_urgent(self):
        real=dict(self.r,kind="casting")
        self.assertIn('data-job-closing="true"',app.render_card(real,"en",{},{},"2026-12-13"))
        date_only=dict(real,time=None)
        out=app.render_card(date_only,"en",{},{},"2026-12-13")
        self.assertIn('data-job-closing="true"',out)
        self.assertIn('data-job-expires="2027-06-08T23:00:00Z"',out)
        self.assertNotIn('23:00',out.split('</summary>',1)[0].split('data-job-closing="true"',1)[1])
        for r in (dict(real,date=None,time=None), dict(real,event=True),
                  dict(real,expiryOverride="2027-06-07T00:00:00Z"),
                  dict(real,date=None,time=None,expiryOverride="2027-06-07T00:00:00Z"),
                  dict(real,kind="job"),dict(real,kind="participation")):
            with self.subTest(r=r):
                self.assertNotIn('data-job-closing=',app.render_card(r,"en",{},{},"2026-12-13"))

    def test_only_explicit_localized_notice_skips_board_renderer(self):
        doc = '<html lang="fr" data-au-jobs-unavailable="true"><head></head><body>Notice</body></html>'
        args = ({"checked":"2026-12-15","records":[]},)
        self.assertIsNone(app.render_edition(doc, *args, "fr", {}, {}, "2026-12-15T12:00:00Z"))
        with self.assertRaisesRegex(ValueError, "Jobs edition en"):
            app.render_edition(doc, *args, "en", {}, {}, "2026-12-15T12:00:00Z")
        with self.assertRaisesRegex(ValueError, "Jobs edition fr"):
            app.render_edition(doc.replace(' data-au-jobs-unavailable="true"', ''), *args, "fr", {}, {}, "2026-12-15T12:00:00Z")
    def test_rolling_not_guaranteed_and_has_review_cutoff(self):
        self.r.update(date=None,time=None,kind="participation")
        self.assertEqual(app.expire(self.r,"2026-12-13")[1],"editorial-review")
        self.assertIn("Rolling",app.render_card(self.r,"en",{},{},"2026-12-13"))

if __name__=="__main__":unittest.main()
