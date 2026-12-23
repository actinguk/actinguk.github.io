import unittest
from jobs_locale import extract, LOCALES, key, render
from refresh_jobs_date import refresh, label

def html(day, extra="Example"):
    return ('<!doctype html><html lang="en-GB"><head><link rel="canonical" href="https://actinguk.com/casting-opportunities/"></head><body>'
            f'<p><strong>Acting UK listings checked:</strong> <time datetime="{day}">{label(day,"en")}</time>.</p><p>{extra}</p></body></html>')
def packs(src):
    inventory=extract(src)
    return {l:dict(route=inventory["route"],schema=1,locale=l,reviewed=True,
        source_sha256=inventory["source_sha256"],translations={k:v["english"] for k,v in inventory["fields"].items()})
        for l in LOCALES}
# East Asian render requires numbered month/day pairs; fix fixture's known date.
def reviewed(src, day):
    p=packs(src)
    for l,v in p.items():
        v["translations"][key(label(day,"en"))]=label(day,l)
        render(src,v)
    return p

class DateOnlyJobs(unittest.TestCase):
    def test_day_rollover_all_locales(self):
        old=html("2026-12-22"); new=html("2027-01-01")
        p=reviewed(old,"2026-12-22"); out=refresh(old,new,p)
        self.assertEqual(set(out),LOCALES)
        for l,v in out.items():
            self.assertIn(label("2027-01-01",l),render(new,v))
            self.assertEqual(p[l]["source_sha256"],extract(old)["source_sha256"])
    def test_content_change_refused(self):
        old=html("2026-12-22")
        self.assertIsNone(refresh(old,html("2026-12-23","Changed"),reviewed(old,"2026-12-22")))
    def test_stale_or_missing_pack_refused(self):
        old=html("2026-12-22"); new=html("2026-12-23")
        p=reviewed(old,"2026-12-22"); p["de"]["source_sha256"]="bad"
        self.assertIsNone(refresh(old,new,p))
        p=reviewed(old,"2026-12-22"); p.pop("de")
        self.assertIsNone(refresh(old,new,p))
    def test_unchanged_backward_and_bad_stamp_refused(self):
        old=html("2026-12-22"); p=reviewed(old,"2026-12-22")
        self.assertIsNone(refresh(old,old,p))
        self.assertIsNone(refresh(old,html("2026-12-21"),p))
        self.assertIsNone(refresh(old,html("2026-12-23").replace("23rd","23th"),p))

if __name__=="__main__":
    unittest.main()
