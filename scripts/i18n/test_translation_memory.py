import json
import os
import tempfile
from pathlib import Path
import unittest

from translation_memory import units, readiness, materialize, read_memory, snapshot, LOCALES

SRC='''<html lang="en-GB"><head><title>Acting UK</title></head><body>
    <p>Read our <a href="/guides/">guide</a> before applying.</p>
    <p>Try this <a href="/guides/">guide</a> today.</p>
    <img src="/logo.png" alt="House">
    </body></html>'''

def index_for(source=SRC):
    rows=units(source)
    return {"phrases":{key:ctx for _,key,ctx in rows},
            "pages":{"/about/":{"slots":{i:key for i,key,_ in rows},"dynamic_blockers":[]}}}
def reviewed(index):
    return {key:("reviewed","Translated "+ctx["source"]) for key,ctx in index["phrases"].items()}

class MemoryTest(unittest.TestCase):
    def test_context_not_bare_text(self):
        guides=[(k,v) for i,k,v in units(SRC) if v["source"]=="guide"]
        self.assertEqual(len(guides),2)
        self.assertNotEqual(guides[0][0],guides[1][0])
        self.assertEqual(guides[0][1]["leading"],"Read our")
        self.assertEqual(guides[0][1]["trailing"],"before applying.")
        self.assertEqual(units(SRC),units(SRC))
        self.assertNotIn("href",json.dumps(guides))
    def test_deterministic_status_and_each_language(self):
        idx=index_for()
        mem={"uk":reviewed(idx)}
        x=readiness(idx,mem)
        self.assertEqual(tuple(x["locales"]), LOCALES)
        self.assertEqual(x["locales"]["uk"]["counts"]["ready"],1)
        self.assertEqual(x["locales"]["zh-cn"]["counts"]["missing"],1)
        self.assertEqual(readiness(idx,mem),x)
        key=next(iter(mem["uk"]))
        mem["uk"][key]=("draft","Pending check")
        self.assertEqual(readiness(idx,mem)["locales"]["uk"]["counts"]["needs_review"],1)
        with self.assertRaisesRegex(ValueError,"Unreviewed"):materialize(SRC,"uk",mem)
    def test_source_revision_and_dynamic_gate(self):
        idx=index_for()
        mem={"zh-cn":reviewed(idx)}
        a=materialize(SRC,"zh-cn",mem)
        b=materialize(SRC+"\n","zh-cn",mem)
        self.assertNotEqual(a["source_sha256"],b["source_sha256"])
        self.assertEqual(a["translations"],b["translations"])
        with self.assertRaisesRegex(ValueError,"Unsupported dynamic"):materialize(SRC.replace("</body>",'<script src="/assets/index.js"></script></body>'),"zh-cn",mem)
        idx["pages"]["/about/"]["dynamic_blockers"]=["/assets/index.js"]
        self.assertEqual(readiness(idx,mem)["locales"]["zh-cn"]["counts"]["dynamic_blocked"],1)
    def test_invalid_attribute_not_ready(self):
        idx=index_for()
        mem={"uk":reviewed(idx)}
        key=next(k for k,c in idx["phrases"].items() if c["kind"]=="attr:alt")
        mem["uk"][key]=("reviewed","evil\nline")
        self.assertEqual(readiness(idx,mem)["locales"]["uk"]["counts"]["missing"],1)
    def test_not_empty_locale_and_not_arbitrary_paths(self):
        with self.assertRaisesRegex(ValueError,"Unsupported"):read_memory({"schema":1,"locales":{"ru":{}}})
        if not os.path.exists('/tmp/actinguk-reserve-impl/sitemap.xml'):self.skipTest("No source snapshot")
        try: import inventory
        except ModuleNotFoundError:self.skipTest("No canonical inventory module")
        with self.assertRaisesRegex(ValueError,"absent"):snapshot('/tmp/actinguk-reserve-impl',{'/statistics/'})

if __name__=="__main__":unittest.main()
