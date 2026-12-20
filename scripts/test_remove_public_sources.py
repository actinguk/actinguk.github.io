import unittest
from remove_public_sources import remove


class PublicSourcesTest(unittest.TestCase):
    def test_wrapped_localized_panel_keeps_credit_and_application(self):
        before = '<figure><figcaption><a href="/licence">Licence</a></figcaption></figure>'
        after = '<aside><a class="apply" href="/auditions">Apply</a></aside><audio src="/asset.mp3"></audio>'
        part = '<div class="wide sources"><h2>Fonti e approfondimenti</h2><div><p><a>Fonte</a></p></div></div>'
        self.assertEqual(remove(before + part + after, "it/news/story.html"), (before + after, 1))

    def test_unwrapped_link_run_preserves_editorial_note(self):
        before = '<div class="content"><p>Main copy.</p>\n'
        after = '  <p><em>Independently written.</em></p>\n</div>'
        part = ('  <h2>Sources and further information</h2>\n'
                '  <p><a href="https://example.com/">Official source</a></p>\n'
                '  <p><a href="/other">More <strong>info</strong></a></p>\n')
        self.assertEqual(remove(before + part + after, "news/story.html"), (before + after, 1))

    def test_keeps_coach_references_and_inline_javascript(self):
        html = ('<div class="sources"><span>Research reference</span><a>Coach</a></div>'
                '<script>const markup = "<div class=\'sources\'>";</script>')
        self.assertEqual(remove(html, "ko/coaches/someone.html"), (html, 0))

    def test_refuses_unexpected_unwrapped_heading_for_manual_review(self):
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            remove('<h2>Sources and further information</h2><table></table>', "news/story.html")


if __name__ == "__main__":
    unittest.main()
