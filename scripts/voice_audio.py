"""Allowlisted evergreen English voice-feature narration and translated player overlays."""
from datetime import date
from pathlib import Path
import json
import re
from bs4 import BeautifulSoup

VOICE_ROUTES = frozenset("/voice-acting-jobs/"+s+".html" for s in (
    "voice-acting-pay-uk",
    "video-game-voice-acting",
    "ai-voice-cloning-performer-rights-uk",
    "hitchcock-blackmail-1929-history-of-voice-acting",
))
INTERNATIONAL_ACCENT = "/guides/auditioning-in-english-with-an-international-accent.html"
INTERNATIONAL_GUIDE = "/guides/international-students-acting-in-the-uk.html"
GUIDE_ROUTES = frozenset({"/guides/should-actors-keep-their-natural-accent.html", INTERNATIONAL_GUIDE, INTERNATIONAL_ACCENT})
EVERGREEN_ROUTES = VOICE_ROUTES | GUIDE_ROUTES
MP3 = re.compile(r"/assets/audio/[a-f0-9]{64}\.mp3\Z")
LABELS = {
    "de": ("Englische Audiofassung", "Artikel auf Englisch anhören", "MP3 auf Englisch"),
    "fr": ("Version audio en anglais", "Écouter l’article en anglais", "MP3 en anglais"),
    "es": ("Versión de audio en inglés", "Escuchar el artículo en inglés", "MP3 en inglés"),
    "it": ("Versione audio in inglese", "Ascolta l’articolo in inglese", "MP3 in inglese"),
    "uk": ("Аудіоверсія англійською мовою", "Прослухати статтю англійською", "MP3 англійською"),
    "ja": ("英語音声版", "記事を英語で聴く", "英語のMP3"),
    "ko": ("영어 음성판", "영어로 기사 듣기", "영어 MP3"),
    "zh-cn": ("英语音频版", "用英语收听文章", "英语 MP3"),
}

def supported_route(route):
    return route in EVERGREEN_ROUTES or re.fullmatch(r"/(?:news|london-fringe-theatre)/[a-z0-9-]+\.html",route) is not None

def eligible_route(route,published,today,preserved):
    return supported_route(route) and (route in preserved or published==today or (route in EVERGREEN_ROUTES and published<=today))

def localized_players(site):
    """Enhance only published translations and only when their corresponding English MP3 exists."""
    manifest=site/"assets/audio/manifest.json"
    if not manifest.is_file():
        return 0
    rows={r["article"]:r for r in json.loads(manifest.read_text()).get("articles",[]) if r["article"] in VOICE_ROUTES or r["article"] in {INTERNATIONAL_GUIDE, INTERNATIONAL_ACCENT}}
    total=0
    for route,row in rows.items():
        mp3=row["audio"]
        if not MP3.fullmatch(mp3):
            raise ValueError("Unexpected voice MP3 path")
        if not (site/mp3.lstrip("/")).is_file():
            continue
        for locale,(caption,aria,fallback) in LABELS.items():
            destination=site/(locale+route)
            if not destination.is_file():
                continue
            soup=BeautifulSoup(destination.read_text(encoding="utf-8"),"html.parser")
            if soup.select_one('meta[name="robots"][content*="noindex"]'):
                continue
            hero=soup.select_one("main article .hero")
            headline=hero.select_one("h1") if hero else None
            if not headline or hero.select_one(".article-audio"):
                continue
            player=soup.new_tag("section",attrs={"class":"article-audio voice-english-audio","aria-label":caption})
            visible=soup.new_tag("p",attrs={"class":"voice-audio-language"})
            visible.string=caption+" (AI)"
            player.append(visible)
            audio=soup.new_tag("audio",attrs={"controls":"","preload":"metadata","aria-label":aria})
            audio.append(soup.new_tag("source",src=mp3,type="audio/mpeg"))
            link=soup.new_tag("a",href=mp3);link.string=fallback;audio.append(link)
            player.append(audio)
            headline.insert_after(player)
            if not soup.select_one('link[href^="/assets/article-audio.css"]'):
                soup.head.append(soup.new_tag("link",rel="stylesheet",href="/assets/article-audio.css?v=20261125-2"))
            if not soup.select_one('script[src^="/assets/article-audio.js"]'):
                soup.body.append(soup.new_tag("script",src="/assets/article-audio.js?v=20261125-2",defer=""))
            destination.write_text(str(soup),encoding="utf-8")
            total+=1
    return total

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--site",required=True,type=Path)
    args=parser.parse_args()
    print("Localized English-narration players:",localized_players(args.site))
