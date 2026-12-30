#!/usr/bin/env python3
"""Build static audio editions. Source articles are never modified."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import urllib.request
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from editorial_dates import normalise_text
from voice_audio import EVERGREEN_ROUTES, supported_route, eligible_route

VOICE = os.getenv("KOKORO_VOICE", "bf_isabella")
VERSION = "kokoro-0.9.4-v1-0-64k-v2"
ORDINAL_POLICY = "spoken-en-gb-ordinals-v2"
RATE = 24000
SECTIONS = ("news", "london-fringe-theatre")
# The reserved, noindex technical publishing probe is not an editorial article.
TECHNICAL_PROBE = "/news/automation-probe.html"
RETENTION = 30
MAX_BYTES = 850_000_000
ROOT = Path(__file__).resolve().parents[1]

def clean(text):
    return " ".join(text.split())

def extract(path,voice_editorial=False):
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    article = soup.select_one("main article")
    if not article:
        return None
    hero = article.select_one(".hero")
    body = article.select_one(".content")
    stamp = hero.select_one("time[datetime]") if hero else None
    if not hero or not body or not stamp:
        return None
    try:
        published = dt.date.fromisoformat(stamp["datetime"][:10])
    except ValueError:
        return None
    title = clean(hero.select_one("h1").get_text(" ", strip=True))
    parts = [title]
    lead = hero.select_one(".lead")
    if lead:
        parts.append(clean(lead.get_text(" ", strip=True)))
    # Work on a copy so removing spoken reference numbers cannot remove visible citations.
    exclude_references=voice_editorial or path.name=="british-regional-accents-acting-dialect-ai.html"
    spoken_body=BeautifulSoup(str(body),"html.parser") if exclude_references else body
    if exclude_references:
        for citation in spoken_body.select(".voice-reference"):citation.decompose()
    for el in spoken_body.select("p,h2,h3,li,blockquote"):
        if el.find_parent(class_=["sources", "side"]):
            continue
        if el.find_parent(["li", "blockquote"]):
            continue
        text = clean(el.get_text(" ", strip=True))
        if text:
            parts.append(text)
    if len(parts) < 3:
        return None
    return soup, hero, published, parts

def narration_parts(parts):
    return [normalise_text(part, speech=True) for part in parts]

def needs_regeneration(original, spoken, prior, approved_revision=None):
    if prior is None:
        return True
    # Only an explicitly approved body revision may replace settled narration.
    # Match the exact spoken digest and preserve the previous direct MP3 link.
    desired=key_for(spoken)
    if approved_revision == desired:
        return not prior.get("audio", "").endswith("/"+desired+".mp3")
    old_policy = prior.get("ordinal_policy")
    if old_policy == ORDINAL_POLICY:
        return False
    if prior.get("audio", "").endswith("/"+key_for(spoken)+".mp3"):
        return False
    if old_policy == "spoken-en-gb-ordinals-v1":
        previous = [normalise_text(part, speech=True, legacy=True) for part in original]
        return previous != spoken
    return original != spoken

def audio_records(row):
    """Keep existing direct MP3 links available after publishing a corrected rendition."""
    yield row
    yield from row.get("audio_history", [])

def record_replacement(url, published, name, seconds, size, prior):
    result = {"article":url,"audio":"/assets/audio/"+name,"published":published.isoformat(),
              "duration_seconds":round(seconds,1),"bytes":size,"ordinal_policy":ORDINAL_POLICY}
    if prior:
        history = {v["audio"]: {"audio":v["audio"], "bytes":v["bytes"]} for v in audio_records(prior)
                   if v["audio"] != result["audio"] and v.get("bytes")}
        if history:
            result["audio_history"] = list(history.values())
        result["ordinal_revision"] = "regenerated"
    return result

def key_for(parts):
    return hashlib.sha256((VERSION+"\n"+VOICE+"\n"+"\n".join(parts)).encode()).hexdigest()

def duration(path):
    result = subprocess.run(["ffprobe","-v","error","-select_streams","a:0","-show_entries",
        "format=duration:stream=codec_name","-of","json",str(path)],
        capture_output=True,text=True,check=True)
    data=json.loads(result.stdout)
    seconds=float(data["format"]["duration"])
    if not 3 < seconds < 1800 or data["streams"][0]["codec_name"] != "mp3":
        raise ValueError("Invalid audio")
    return seconds

def engine():
    import torch
    from kokoro import KPipeline
    torch.set_num_threads(min(4,os.cpu_count() or 1))
    return KPipeline(lang_code="b", repo_id="hexgrad/Kokoro-82M", device="cpu")

def render(pipeline, parts, target):
    import numpy as np
    import soundfile as sf
    clips=[]
    for paragraph in parts:
        for _, phonemes, audio in pipeline(paragraph, voice=VOICE, speed=1.0):
            if audio is None or not phonemes:
                raise ValueError("Empty narration segment")
            chunk=np.asarray(audio,dtype=np.float32).reshape(-1)
            if not np.isfinite(chunk).all() or len(chunk)<100:
                raise ValueError("Invalid narration segment")
            clips.append(chunk)
        clips.append(np.zeros(int(RATE*.25),dtype=np.float32))
    if not clips:
        raise ValueError("No narration")
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/"speech.wav"
        sf.write(wav,np.concatenate(clips),RATE)
        pending=target.with_suffix(".pending.mp3")
        try:
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(wav),
                "-af","loudnorm=I=-16:TP=-1.5:LRA=11","-ac","1","-ar","24000",
                "-codec:a","libmp3lame","-b:a","64k",str(pending)],check=True)
            duration(pending)
            pending.replace(target)
        finally:
            pending.unlink(missing_ok=True)

def attach(soup, hero, path, seconds):
    block=soup.new_tag("section",attrs={"class":"article-audio","aria-label":"Article narration"})
    audio=soup.new_tag("audio",attrs={"controls":"","preload":"metadata","aria-label":"Listen to this article"})
    source=soup.new_tag("source",attrs={"src":path,"type":"audio/mpeg"})
    audio.append(source)
    link=soup.new_tag("a",href=path)
    link.string="Listen to the MP3"
    audio.append(link)
    block.append(audio)
    headline=hero.find("h1")
    if headline:
        headline.insert_after(block)
    else:
        hero.insert_after(block)
    style=soup.new_tag("link",rel="stylesheet",href="/assets/article-audio.css?v=20261125-2")
    soup.head.append(style)
    script=soup.select_one('script[src="/assets/article-audio.js"]')
    if script:
        script["src"]="/assets/article-audio.js?v=20261125-2"
    else:
        soup.body.append(soup.new_tag("script",src="/assets/article-audio.js?v=20261125-2",defer=""))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--site",type=Path,required=True)
    parser.add_argument("--cache",type=Path,required=True)
    parser.add_argument("--today",type=dt.date.fromisoformat,default=dt.datetime.now(ZoneInfo("Europe/London")).date())
    parser.add_argument("--require-audio",action="store_true")
    parser.add_argument("--limit",type=int,default=0)
    args=parser.parse_args()
    args.cache.mkdir(parents=True,exist_ok=True)
    out=args.site/"assets"/"audio"
    out.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request("https://actinguk.com/assets/audio/manifest.json", headers={"User-Agent": "ActingUK-Audio-Preservation/1.0", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=40) as response:
        previous = json.load(response)
    if not previous.get("articles"):
        raise RuntimeError("Cannot establish existing audio inventory; refusing to replace live deployment")
    pipeline=None
    report={}
    errors=[]
    preserved={}
    for row in previous["articles"]:
        if row["article"] == TECHNICAL_PROBE:
            # Do not carry temporary test narration into the next live manifest.
            continue
        if not supported_route(row["article"]):
            raise RuntimeError("Unexpected article URL")
        for entry in audio_records(row):
            name=entry["audio"].removeprefix("/assets/audio/")
            if not re.fullmatch(r"[0-9a-f]{64}\.mp3", name) or entry["audio"] != "/assets/audio/"+name:
                raise RuntimeError("Unexpected existing audio URL; refusing to change it")
            target=out/name
            if not target.exists():
                cached=args.cache/name
                if cached.is_file() and cached.stat().st_size==entry.get("bytes"):
                    shutil.copyfile(cached,target)
                else:
                    request=urllib.request.Request("https://actinguk.com"+entry["audio"],headers={"User-Agent":"ActingUK-Audio-Preservation/1.0"})
                    with urllib.request.urlopen(request,timeout=60) as response:
                        with target.open("xb") as f: shutil.copyfileobj(response,f)
            if entry.get("bytes") and target.stat().st_size!=entry["bytes"]:
                raise RuntimeError("Existing audio byte count mismatch: "+entry["audio"])
            duration(target)
        preserved[row["article"]]=row
        report[row["article"]]=row
    eligible=[]
    for section in SECTIONS:
        for path in sorted((args.site/section).glob("*.html")):
            article_url="/"+str(path.relative_to(args.site))
            if article_url == TECHNICAL_PROBE:
                continue
            item=extract(path)
            if not item: continue
            soup,hero,published,parts=item
            if eligible_route(article_url,published,args.today,preserved):
                eligible.append((path,soup,hero,published,parts))
    # Explicit evergreen paths only: retry every future build, never narrate hub or locale text.
    if not args.limit:
        for route in sorted(EVERGREEN_ROUTES):
            path=args.site/route.lstrip("/")
            if not path.is_file():continue
            item=extract(path,voice_editorial=True)
            if not item:continue
            soup,hero,published,parts=item
            if eligible_route(route,published,args.today,preserved):
                eligible.append((path,soup,hero,published,parts))
    if args.limit:
        selected=[]
        for section in SECTIONS:
            match=next((item for item in eligible if item[0].parent.name==section),None)
            if match: selected.append(match)
        eligible=selected[:args.limit]
    revision_path=ROOT/"content/audio-revisions.json"
    approved_revisions=json.loads(revision_path.read_text()) if revision_path.exists() else {}
    regenerated=0
    reviewed_unchanged=0
    def write_player(soup,hero,path,row):
        player=hero.select_one("audio")
        if player:
            src=player.select_one("source")
            if src:
                src["src"]=row["audio"]
            player["src"]=row["audio"] if not src else None
            if src and "src" in player.attrs:
                del player["src"]
            for fallback in player.select("a[href]"):
                fallback["href"]=row["audio"]
        else:
            attach(soup,hero,row["audio"],row["duration_seconds"])
        if row["article"] in EVERGREEN_ROUTES:
            block=hero.select_one(".article-audio")
            if block and not block.select_one(".voice-audio-language"):
                caption=soup.new_tag("p",attrs={"class":"voice-audio-language"})
                caption.string="English narration (AI)"
                block.insert(0,caption)
        formatted=subprocess.run(["node",str(ROOT/"scripts/format_articles.mjs"),"--stdin"],
            input=str(soup),text=True,capture_output=True,check=True).stdout
        path.write_text(formatted,encoding="utf-8")

    for path,soup,hero,published,original in eligible:
        article_url="/"+str(path.relative_to(args.site))
        prior=preserved.get(article_url)
        parts=narration_parts(original)
        if not needs_regeneration(original,parts,prior,approved_revisions.get(article_url)):
            row=dict(prior)
            if row.get("ordinal_policy")!=ORDINAL_POLICY:
                reviewed_unchanged+=1
                row.update(ordinal_policy=ORDINAL_POLICY,ordinal_revision="unchanged")
            report[article_url]=row
            write_player(soup,hero,path,row)
            continue
        digest=key_for(parts)
        name=f"{digest}.mp3"
        cached=args.cache/name
        try:
            if cached.exists():
                duration(cached)
            else:
                if pipeline is None:
                    pipeline=engine()
                render(pipeline,parts,cached)
            seconds=duration(cached)
            if not (out/name).exists():
                shutil.copyfile(cached,out/name)
            row=record_replacement(article_url,published,name,seconds,cached.stat().st_size,prior)
            write_player(soup,hero,path,row)
            report[article_url]=row
            if prior:
                regenerated+=1
            print("REGENERATED" if prior else "AUDIO",path.name,round(seconds,1),flush=True)
        except Exception as exc:
            errors.append({"article":str(path.relative_to(args.site)),"error":str(exc)})
            print("WARNING:",path.name,exc,flush=True)
            if prior:
                # Retain working playback and retry this unmarked row on a later build.
                write_player(soup,hero,path,prior)
    if args.require_audio and (errors or not report):
        raise SystemExit("Audio preview failed: "+str(errors))
    (out/"manifest.json").write_text(json.dumps({"voice":VOICE,"retention_days":None,"ordinal_policy":ORDINAL_POLICY,
        "ordinal_regenerated_this_run":regenerated,"ordinal_reviewed_unchanged_this_run":reviewed_unchanged,
        "generated_at":dt.datetime.now(dt.timezone.utc).isoformat(),"articles":list(report.values()),"errors":errors},indent=2))
    total=sum(p.stat().st_size for p in args.site.rglob("*") if p.is_file())
    if total>MAX_BYTES:
        raise SystemExit("Website exceeds safe Pages storage budget")
    print(f"Audio: {len(report)}/{len(eligible)}; site bytes: {total}; errors: {len(errors)}")
if __name__=="__main__":
    main()
