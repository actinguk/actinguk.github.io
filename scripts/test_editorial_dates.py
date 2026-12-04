import datetime as dt
import unittest

from editorial_dates import normalise_html, normalise_text
from build_audio import ORDINAL_POLICY, narration_parts, needs_regeneration, record_replacement


class EditorialDateTests(unittest.TestCase):
    def test_single_dates_and_ranges(self):
        examples = {
            "on 2 January and 3rd March": "on 2nd January and 3rd March",
            "12th December 2026": "12th December 2026",
            "10–13 Nov": "10th–13th Nov",
            "15 to 24 December": "15th to 24th December",
            "2, 3 and 4 December": "2nd, 3rd and 4th December",
            "from 31st December to 1 January": "from 31st of December to 1st January",
            "It opens on two November and runs until twenty-one November.":
                "It opens on 2nd November and runs until 21st November.",
            "on 2&nbsp;November": "on 2nd&nbsp;November",
            "3RD DECEMBER": "3RD DECEMBER",
            "third December to second January": "3rd of December to 2nd January",
            "on the 23 March": "on the 23rd of March",
            "11st, 12nd and 13rd January": "11th, 12th and 13th January",
        }
        for a,b in examples.items():
            with self.subTest(a=a):
                self.assertEqual(normalise_text(a),b)
                self.assertEqual(normalise_text(b),b)

    def test_ranks_are_ordinals_not_counts(self):
        examples = {
            "Finished 2, came 3 overall.": "Finished 2nd, came 3rd overall.",
            "a 21st-century run in 2 place": "a 21st-century run in 2nd place",
            "the 101st performance": "the 101st performance",
            "the 3 of January": "the 3rd of January",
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
        want=old.replace('>2 November</time>','>2nd November</time>')
        self.assertEqual(normalise_html(old),want)
        self.assertEqual(normalise_html(want),want)

    def test_audio_migration_is_selective_and_idempotent(self):
        prior={"audio":"/assets/audio/"+("a"*64)+".mp3","bytes":123}
        old=["Show opens 2 Nov", "Two performers finished 3rd."]
        spoken=narration_parts(old)
        self.assertEqual(spoken,["Show opens second November","Two performers finished third."])
        self.assertTrue(needs_regeneration(old,spoken,prior))
        self.assertFalse(needs_regeneration(spoken,spoken,prior))
        v1={**prior,"ordinal_policy":"spoken-en-gb-ordinals-v1"}
        self.assertFalse(needs_regeneration(old,spoken,v1))
        recent=["third December to second January"]
        self.assertEqual(narration_parts(recent),["third of December to second January"])
        self.assertTrue(needs_regeneration(recent,narration_parts(recent),v1))
        fixed=record_replacement("/news/show.html",dt.date(2026,11,2),"b"*64+".mp3",53,234,prior)
        self.assertEqual(fixed["ordinal_policy"],ORDINAL_POLICY)
        self.assertEqual(fixed["audio_history"],[{"audio":prior["audio"],"bytes":123}])
        self.assertFalse(needs_regeneration(old,spoken,fixed))


if __name__=="__main__":
    unittest.main()
