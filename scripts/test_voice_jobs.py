import importlib.util
import json
from pathlib import Path
from datetime import datetime, timezone
import re
import sys
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
spec=importlib.util.spec_from_file_location("opportunity_batch",HERE/"render-opportunity-batch.py")
batch=importlib.util.module_from_spec(spec);spec.loader.exec_module(batch)
from voice_jobs import LABELS,validate_voice,transform,selection
from expire_jobs import filter_page
sys.path.insert(0,str(HERE/"i18n"))
from static_locale import render as locale_render

class VoiceJobsTests(unittest.TestCase):
    def setUp(self):
        self.row={"id":"fixture-actor","kind":"casting","title":"Fixture voice performer","organization":"Fixture producer",
              "location":"London","summary":"Paid voice performance. Source terms apply.",
              "url":"https://example.org/voice?a=1&b=2","date":"2027-06-08","time":"12:00",
              "voice":{"type":"audio-drama","mode":"remote","experience":"unspecified","ai":"unspecified","pay":"£200/session","verifiedOn":"2026-12-27"}}
        self.data={"checked":"2026-12-27","records":[self.row]}
        self.page=(ROOT/"voice-acting-jobs/index.html").read_text()
        self.now="2027-06-08T10:59:59Z"
    def render(self,locale="en",data=None,now=None):
        page=self.page
        if locale!="en":
            pack=json.loads((HERE/"i18n/static-reviewed"/f"voice-acting-jobs.{locale}.json").read_text())
            page=locale_render(page,pack,"zh-CN" if locale=="zh-cn" else locale)
        ids={x["id"] for x in (data or self.data)["records"]}
        return transform(page,data or self.data,locale,{i:f"Local title {i}" for i in ids},{i:f"Local copy {i}" for i in ids},now or self.now,batch.expire,batch.date_label,batch.local_place,batch.UK_TIME)
    def test_all_nine_source_locked_hub_editions_render_and_preserve_other_sections(self):
        for locale in LABELS:
            with self.subTest(locale=locale):
                out=self.render(locale)
                self.assertIn('id="voice-fixture-actor"',out)
                self.assertIn('https://example.org/voice?a=1&amp;b=2',out)
                self.assertIn('data-job-expires="2027-06-08T11:00:00Z"',out)
                self.assertIn('data-voice-mode="remote"',out)
                self.assertIn('£200/session',out)
                self.assertIn(LABELS[locale][-1],out)
                self.assertEqual(out.count('data-voice-rendered="true"'),1)
                for sec in ("craft","rights","history","agencies"):
                    self.assertIn('id="'+sec+'"',out)
                self.assertNotIn('voice-jobs-sources',out)
                for competitor in ('backstage.com/casting/open-casting-calls/voiceover','castingcallback.com/uk/voice-over-auditions','castingcall.club/'):
                    self.assertNotIn(competitor,out)
                self.assertNotIn('<select ',out)
                with self.assertRaisesRegex(ValueError,"applied twice"):
                    transform(out,self.data,locale,{}, {},self.now,batch.expire,batch.date_label,batch.local_place,batch.UK_TIME)
    def test_expiry_same_clock_as_general_board_and_empty_state(self):
        out=self.render(now="2027-06-08T11:00:00Z")
        self.assertNotIn('id="voice-fixture-actor"',out)
        self.assertIn('data-voice-count>0',out)
        live=self.render()
        expired=filter_page(live,datetime(2027,6,8,11,tzinfo=timezone.utc))
        self.assertNotIn('id="voice-fixture-actor"',expired)
        self.assertIn('data-voice-count>0',expired)
        self.assertIn('<p id="voice-filter-empty">',expired)
        self.assertIn('/assets/jobs-expiry.js',expired)
    def test_role_counts_are_exact_and_expire(self):
        self.row["voice"]["roleCount"]=4
        for locale in LABELS:
            out=self.render(locale)
            self.assertIn('data-voice-role-count="4"',out)
            self.assertIn('data-voice-roles>4',out)
            expired=filter_page(out,datetime(2027,6,8,11,tzinfo=timezone.utc))
            self.assertIn('data-voice-roles>0',expired)
        self.row["voice"]["roleCount"]=0
        with self.assertRaises(ValueError):validate_voice(self.row,batch.valid_day)
    def test_explicit_classification_only_and_filter_options_no_phantoms(self):
        a=dict(self.row,id="second-voice",url="https://example.org/other",voice=dict(self.row["voice"],type="game",mode="studio"))
        b={k:v for k,v in self.row.items() if k!="voice"}|{"id":"sound-not-voice","title":"Sound engineer voice work"}
        out=self.render(data={"checked":self.data["checked"],"records":[self.row,a,b]})
        self.assertNotIn('voice-sound-not-voice',out)
        self.assertIn('data-voice-filter="mode"',out); self.assertIn('data-voice-filter="type"',out)
        self.assertNotIn('data-voice-filter="experience"',out)
        self.assertNotIn('value="hybrid"',out)
        self.assertEqual(out.count('class="voice-job-card"'),2)
    def test_duplicate_role_and_same_source_distinct_roles(self):
        a=dict(self.row,id="duplicate-fixture")
        with self.assertRaisesRegex(ValueError,"Duplicate live voice role"):
            selection({"checked":self.data["checked"],"records":[self.row,a]},batch.expire,self.now)
        a["title"]="Other distinct voice role"
        self.assertEqual(len(selection({"checked":self.data["checked"],"records":[self.row,a]},batch.expire,self.now)),2)
    def test_validation_and_rolling_recheck_date(self):
        validate_voice(self.row,batch.valid_day)
        for changes in ({"kind":"job"},{"url":"https://www.backstage.com/casting/test/"},{"url":"https://castingcallback.com/test/"},{"voice":dict(self.row["voice"],pay="")},{"voice":dict(self.row["voice"],ai="safe")}):
            with self.assertRaises(ValueError):validate_voice(self.row|changes,batch.valid_day)
        rolling=self.row|{"date":None,"time":None}
        x=batch.expire(rolling,"2027-01-15")
        self.assertEqual(x,batch.expire(rolling,"2026-12-27"))
        self.assertEqual(x[1],"editorial-review")
        rolling["voice"]=dict(self.row["voice"]);rolling["voice"].pop("verifiedOn")
        with self.assertRaisesRegex(ValueError,"requires own source recheck"):
            validate_voice(rolling,batch.valid_day)
    def test_actual_build_exports_hub_and_runs_shared_overlay_after_localisation(self):
        workflow=(ROOT/".github/workflows/kokoro-audio.yml").read_text()
        self.assertIn('training voice-acting-jobs | tar -x -C _site',workflow)
        self.assertLess(workflow.index('publish-languages.py --source .'),workflow.index('render-opportunity-batch.py --source .'))
        self.assertLess(workflow.index('render-opportunity-batch.py --source .'),workflow.index('expire_jobs.py --source .'))

if __name__=="__main__":unittest.main()
