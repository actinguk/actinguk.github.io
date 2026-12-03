import datetime as dt
import unittest

from editorial_dates import normalise_html, normalise_text
from build_audio import ORDINAL_POLICY, narration_parts, needs_regeneration, record_replacement


class EditorialDateTests(unittest.TestCase):
    def test_single_dates_and_ranges(self):
        examples = {
            "on 2 January and 3rd March": "on second January and third March",
            "12th December 2026": "twelfth December 2026",
            "10–13 Nov": "tenth–thirteenth Nov",
            "15 to 24 December": "fifteenth to twenty-fourth December",
            "2, 3 and 4 December": "second, third and fourth December",
            "from 31st December to 1 January": "from thirty-first December to first January",
            "It opens on two November and runs until twenty-one November.":
                "It opens on second November and runs until twenty-first November.",
            "on 2&nbsp;November": "on second&nbsp;November",
            "3RD DECEMBER": "THIRD DECEMBER",
        }
        for a,b in examples.items():
            with self.subTest(a=a):
                self.assertEqual(normalise_text(a),b)
                self.assertEqual(normalise_text(b),b)

    def test_ranks_are_ordinals_not_counts(self):
        examples = {
            "Finished 2, came 3 overall.": "Finished second, came third overall.",
            "a 21st-century run in 2 place": "a twenty-first-century run in second place",
            "the 101st performance": "the one hundred and first performance",
            "the 3 of January": "the third of January",
            "Run 2 times; three actors came.": "Run 2 times; three actors came.",
            "We booked two May performances.": "We booked two May performances.",
            "finished 10 minutes later": "finished 10 minutes later",
            "Act 2, Studio 3, 19:00 and £15": "Act 2, Studio 3, 19:00 and £15",
            "opens in November 2026": "opens in November 2026",
        }
        for a,b in examples.items():
            with self.subTest(a=a):
                self.assertEqual(normalise_text(a),b)

    def test_no_machine_dates_or_links_changed(self):
        old = ('<!doctype html><html><head><meta name="description" content="2 November">'
               '<script type="application/ld+json">{"datePublished":"2026-11-02"}</script>'
               '</head><body><a href="/2-november.html">Tickets</a>'
               '<time datetime="2026-11-02">2 November</time>'
               '<script>const show="3 January";</script><cite>2 November</cite></body></html>')
        want=old.replace('>2 November</time>','>second November</time>')
        self.assertEqual(normalise_html(old),want)
        self.assertEqual(normalise_html(want),want)

    def test_audio_migration_is_selective_and_idempotent(self):
        prior={"audio":"/assets/audio/"+("a"*64)+".mp3","bytes":123}
        old=["Show opens 2 Nov", "Two performers finished 3rd."]
        spoken=narration_parts(old)
        self.assertEqual(spoken,["Show opens second November","Two performers finished third."])
        self.assertTrue(needs_regeneration(old,spoken,prior))
        self.assertFalse(needs_regeneration(spoken,spoken,prior))
        fixed=record_replacement("/news/show.html",dt.date(2026,11,2),"b"*64+".mp3",53,234,prior)
        self.assertEqual(fixed["ordinal_policy"],ORDINAL_POLICY)
        self.assertEqual(fixed["audio_history"],[{"audio":prior["audio"],"bytes":123}])
        self.assertFalse(needs_regeneration(old,spoken,fixed))


if __name__=="__main__":
    unittest.main()
