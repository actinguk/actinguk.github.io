"""Regression test: a retired test narration must not poison the live manifest."""
from datetime import date
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build_audio

TODAY = date(2026, 12, 24).isoformat()
ARTICLE = f"""<!doctype html><html lang="en-GB"><head><title>Real article</title></head>
<body><main><article><div class="hero"><h1>A real article</h1>
<time datetime="{TODAY}"></time><p class="lead">Real introduction.</p></div>
<div class="content"><p>Real reporting.</p></div></article></main></body></html>"""


def row(path, digest, history=None):
    value = {
        "article": path,
        "audio": f"/assets/audio/{digest * 64}.mp3",
        "published": TODAY,
        "duration_seconds": 5.0,
        "bytes": 3,
        "ordinal_policy": build_audio.ORDINAL_POLICY,
    }
    if history:
        value["audio_history"] = history
    return value


class TechnicalProbeTests(unittest.TestCase):
    def test_probe_is_neither_preserved_nor_generated(self):
        original_probe = (build_audio.ROOT / "news/automation-probe.html").read_text()
        # Exercise both the actual restored technical page and a temporary
        # article-shaped test accidentally placed at the same reserved path.
        for probe_html in (original_probe, ARTICLE):
            with self.subTest(probe=probe_html[:60]):
                with tempfile.TemporaryDirectory() as tmp:
                    site = Path(tmp) / "site"
                    for section in build_audio.SECTIONS:
                        (site / section).mkdir(parents=True)
                    probe_path = site / "news/automation-probe.html"
                    probe_path.write_text(probe_html)
                    real_path = site / "news/automation-probe-interview.html"
                    real_path.write_text(ARTICLE)

                    old = {"audio": "/assets/audio/" + "c" * 64 + ".mp3", "bytes": 3}
                    real = row("/news/automation-probe-interview.html", "a", [old])
                    probe = row(build_audio.TECHNICAL_PROBE, "b")
                    manifest = {"articles": [probe, real]}
                    requested = []

                    def fake_urlopen(request, **kwargs):
                        url = request.full_url
                        requested.append(url)
                        if url.endswith("/manifest.json"):
                            return io.BytesIO(json.dumps(manifest).encode())
                        if url.endswith(real["audio"]) or url.endswith(old["audio"]):
                            return io.BytesIO(b"mp3")
                        self.fail(f"Unexpected request: {url}")

                    class Formatted:
                        def __init__(self, text):
                            self.stdout = text

                    def fake_format(args, *, input, **kwargs):
                        self.assertEqual(args[0], "node")
                        return Formatted(input)

                    with (
                        patch("sys.argv", ["build_audio.py", "--site", str(site),
                                          "--cache", str(Path(tmp) / "cache"),
                                          "--today", TODAY]),
                        patch.object(build_audio.urllib.request, "urlopen", fake_urlopen),
                        patch.object(build_audio, "duration", return_value=5.0),
                        patch.object(build_audio.subprocess, "run", fake_format),
                        patch.object(build_audio, "engine",
                                     side_effect=AssertionError("No synthesis expected")),
                    ):
                        build_audio.main()

                    output = site / "assets/audio"
                    actual = json.loads((output / "manifest.json").read_text())
                    self.assertEqual(actual["articles"], [real])
                    self.assertEqual(actual["errors"], [])
                    self.assertFalse(any(url.endswith(probe["audio"]) for url in requested))
                    self.assertFalse((site / probe["audio"].lstrip("/")).exists())
                    self.assertEqual((site / real["audio"].lstrip("/")).read_bytes(), b"mp3")
                    self.assertEqual((site / old["audio"].lstrip("/")).read_bytes(), b"mp3")
                    self.assertEqual(probe_path.read_text(), probe_html)
                    self.assertIn(real["audio"], real_path.read_text())
                    self.assertIn("article-audio", real_path.read_text())


if __name__ == "__main__":
    unittest.main()
