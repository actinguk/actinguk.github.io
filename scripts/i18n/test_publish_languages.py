from html.parser import HTMLParser
import importlib.util
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
import shutil

spec=importlib.util.spec_from_file_location("publish_languages",Path(__file__).with_name("publish-languages.py"))
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class Rollout(unittest.TestCase):
    def test_header_is_additive(self):
        base='<html><head></head><body><header><div><a href="/">Logo</a><nav>Original menu</nav><button class="mobile">Menu</button></div></header></body></html>'
        result=mod.add_control(base,"/","en",{"/about/"})
        self.assertEqual(mod.HEADER.search(base)[0],re.sub(r'<details class="language-chip">.*?</details>',"",mod.HEADER.search(result)[0]))
        self.assertIn('</summary><ul><li class="language-chip-note">',result)
        self.assertIn('href="/fr/about/"',result)
        self.assertNotIn('hreflang',result)

    def test_same_page_reciprocal(self):
        route="/guides/actor-calendar/2026-12-10.html"
        base='<html><head></head><body><header><div>Menu</div></header></body></html>'
        for locale in mod.LANGUAGE:
            out=mod.add_control(base,route,locale,{route})
            self.assertIn(f'href="/fr{route}"',out)
            self.assertEqual(out.count('hreflang='),len(mod.LANGUAGE)+1)
            self.assertNotIn('language-chip-note',out)

    def test_build_rejects_stale_translated_source(self):
        from hashlib import sha256
        root=Path(__file__).resolve().parents[2]
        for path,digest in mod.APPROVED.items():
            local=root/mod.PATHS[path]
            if not local.exists(): continue
            self.assertEqual(sha256(local.read_bytes()).hexdigest(),digest,path)

if __name__=="__main__": unittest.main()
