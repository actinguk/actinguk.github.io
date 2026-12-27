"""Regression tests for translated voice desk details. Fixtures do not depend on current live listings."""
import unittest, json
from pathlib import Path
from voice_jobs import LABELS, localized_pay, localized_org, PAY_TRANSLATIONS,render_card
from voice_agencies import localized_location,render as render_agencies, AGENCY_LOCATIONS, COUNTRIES
from html import escape

LOCALES=("de","fr","es","it","uk","ja","ko","zh-cn")
PAY_FIXTURES=(
"US$350–1,800 flat per role",
"$200/hour (currency not specified)",
"US$600",
"Paid; rate not published",
"$1 per line; $25 minimum (currency not specified)",
"€250–300 flat",
"US$700 lead; US$50 supporting",
)
ORG="Independent developer (name not published)"
class VoiceLocalizationTest(unittest.TestCase):
    def test_seven_pay_phrases_and_organization_render_in_every_language(self):
        for pay in PAY_FIXTURES:
            for locale in LOCALES:
                labels=LABELS[locale]
                x={"id":"fixture","title":"Fixture","summary":"Fixture copy","organization":ORG,"location":"Remote","url":"https://example.org/apply","date":"2027-01-30","time":None,"voice":{"mode":"remote","type":"game","experience":"beginner","ai":"unspecified","pay":pay}}
                out=render_card(x,"2027-01-30","date",locale,labels,"2026-12-27",{"fixture":"Locale title"},{"fixture":"Locale copy"},lambda value,loc:value,lambda value,loc:labels[13],{locale:"UK"})
                expected=localized_pay(x,locale)
                self.assertIn(escape(expected,quote=True),out,(locale,pay))
                if pay!="US$600":self.assertNotEqual(pay,expected,(locale,pay))
                self.assertNotIn(escape(ORG),out,(locale,pay))
                self.assertIn(escape(localized_org(x,locale)),out,(locale,pay))
                self.assertNotIn(" (Original wording)",out)
                self.assertNotIn(labels[13]+" · "+labels[13],out)
        self.assertEqual(localized_pay({"voice":{"pay":"New unreviewed pay wording"}},"de"),"New unreviewed pay wording")
        self.assertEqual(localized_org({"organization":"New Employer Ltd"},"ja"),"New Employer Ltd")
    def test_agency_geography_in_markup_and_preserves_name(self):
        examples={"de":"Sydney und Melbourne","fr":"Sydney et Melbourne","es":"Sídney y Melbourne","it":"Sydney e Melbourne","uk":"Сідней і Мельбурн","ja":"シドニー・メルボルン","ko":"시드니 및 멜버른","zh-cn":"悉尼和墨尔本"}
        for locale,expected in examples.items():
            row={"id":"fixture","name":"Proper Employer Name","country":"AU","location":"Sydney and Melbourne","status":"open","region":"asia-pacific","website":"https://example.org","applicationUrl":"https://example.org/apply","specialisms":[],"verifiedOn":"2026-12-27","summary":{locale:"Localized summary"}}
            result=render_agencies({"checked":"2026-12-27","records":[row]},locale,lambda date,loc:date)
            self.assertEqual(localized_location(row["location"],locale),expected)
            self.assertIn(escape(expected),result)
            self.assertIn("Proper Employer Name",result)
            self.assertNotIn("Sydney and Melbourne",result)
        self.assertEqual(localized_location("Unmapped future city","ja"),"Unmapped future city")
    def test_current_source_has_reviewed_pay_and_city_translations(self):
        root=Path(__file__).resolve().parent.parent
        jobs=json.loads((root/"content/jobs/opportunity-batch.json").read_text())
        agencies=json.loads((root/"content/voice/agency-directory.json").read_text())
        self.assertFalse({r["voice"]["pay"] for r in jobs["records"] if "voice" in r}-PAY_TRANSLATIONS.keys(),
                         "Extend PAY_TRANSLATIONS for newly added pay text")
        self.assertFalse({r["location"] for r in agencies["records"] if r["location"] not in ("UK","United Kingdom",COUNTRIES[r["country"]][0])}-AGENCY_LOCATIONS.keys(),
                         "Extend AGENCY_LOCATIONS for newly added agency locations")
if __name__=="__main__":unittest.main()

