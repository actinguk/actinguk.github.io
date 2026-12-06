#!/usr/bin/env python3
"""Narrate the two rotating guides without changing the legacy audio inventory."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from build_audio import attach, duration, engine, extract, key_for, narration_parts, render

DIARIES = ("news/west-end/index.html", "news/cinema/index.html")
BASE = "https://actinguk.com"


def copy_published(name, target):
    request = Request(f"{BASE}/assets/audio/{name}", headers={"User-Agent": "ActingUK-Diary-Audio/1.0"})
    temp = target.with_suffix(".download")
    try:
        with urlopen(request, timeout=20) as response:
            if not response.headers.get("Content-Type", "").startswith("audio/"):
                return False
            with temp.open("wb") as file:
                shutil.copyfileobj(response, file)
        duration(temp)
        temp.replace(target)
        return True
    except HTTPError as error:
        if error.code != 404:
            raise
        return False
    finally:
        temp.unlink(missing_ok=True)


def build(site, cache):
    manifest = []
    pipeline = None
    output = site / "assets/audio"
    output.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    for name in DIARIES:
        page = site / name
        item = extract(page)
        if not item:
            raise RuntimeError(f"Diary needs a dated hero and readable text: {name}")
        soup, hero, published, copy = item
        parts = narration_parts(copy)
        filename = key_for(parts) + ".mp3"
        local = cache / filename
        if not local.is_file() and not copy_published(filename, local):
            if pipeline is None:
                pipeline = engine()
            render(pipeline, parts, local)
        seconds = duration(local)
        shutil.copyfile(local, output / filename)
        audio = "/assets/audio/" + filename
        attach(soup, hero, audio, seconds)
        formatted = subprocess.run(
            ["node", str(Path(__file__).with_name("format_articles.mjs")), "--stdin"],
            input=str(soup), text=True, capture_output=True, check=True,
        ).stdout
        page.write_text(formatted, encoding="utf-8")
        manifest.append({"page": "/" + name.removesuffix("index.html"), "date": published.isoformat(),
                         "audio": audio, "duration_seconds": seconds})
        print(f"DIARY AUDIO {name}: {seconds:.1f}s", flush=True)
    (output / "diary-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    args = parser.parse_args()
    build(args.site, args.cache)
