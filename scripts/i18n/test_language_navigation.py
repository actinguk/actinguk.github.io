import unittest
from language_navigation import localized_destination as route, localize_anchors, avail_page

class LocaleNav(unittest.TestCase):
 def test_body_and_masthead_same_language(self):
    active={"/","/about/","/guides/","/journal/acting-headshots-london.html"}
    for loc in ("de","fr","es","ko","zh-cn","ja","it","uk"):
      self.assertEqual(route("https://actinguk.com/guides/?a=b#start","/about/",loc,active),f"/{loc}/guides/?a=b#start")
      self.assertEqual(route("../about/index.html","/guides/",loc,active),f"/{loc}/about/")
      self.assertEqual(route("/journal/first-headshots.html","/",loc,active),f"/{loc}/journal/acting-headshots-london.html")
      self.assertEqual(route("#x","/about/",loc,active),"#x")
      self.assertEqual(route("/assets/logo.webp","/",loc,active),"/assets/logo.webp")
      self.assertEqual(route("https://equity.org.uk/example?x=1&y=2","/",loc,active),"https://equity.org.uk/example?x=1&y=2")
      self.assertEqual(route("/statistics","/",loc,active),"/statistics")
 def test_notice_is_not_claimed_as_translation(self):
    out=avail_page("uk","uk",set(),{},True,"/guides/")
    self.assertIn('name="robots" content="noindex,follow"',out)
    self.assertIn('href="/guides/" data-reading-original',out)
    self.assertIn('href="/uk/"',out)
    self.assertNotIn('rel="canonical"',out)
    self.assertNotIn('hreflang=',out)
 def test_unsafe_origin_not_rewritten(self):
    body='<a data-href="/guides/" href="https://[bad">x</a><a href="https://example.org/privacy/">y</a>'
    out=localize_anchors(body,"/about/","zh-cn",{"/guides/"})
    self.assertEqual(out,body)
if __name__=="__main__": unittest.main()
