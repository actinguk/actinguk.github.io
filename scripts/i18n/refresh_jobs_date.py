"""Refresh all reviewed Jobs packs only when the checked-date stamp is the sole change."""
import json
import re
import sys
from datetime import date
from pathlib import Path
from jobs_locale import extract, render, key, LOCALES

STAMP = re.compile(r'(<p><strong>Acting UK listings checked:</strong> <time datetime=")(\d{4}-\d{2}-\d{2})(">)([^<]+)(</time>\.</p>)')
MONTHS = {
    "en": ("January","February","March","April","May","June","July","August","September","October","November","December"),
    "de": ("Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"),
    "fr": ("janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre"),
    "es": ("enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"),
    "it": ("gennaio","febbraio","marzo","aprile","maggio","giugno","luglio","agosto","settembre","ottobre","novembre","dicembre"),
    "uk": ("січня","лютого","березня","квітня","травня","червня","липня","серпня","вересня","жовтня","листопада","грудня"),
}

def label(day, locale):
    d = date.fromisoformat(day)
    y, m, n = d.year, d.month, d.day
    if locale in {"ja", "zh-cn"}:
        return f"{y}年{m}月{n}日"
    if locale == "ko":
        return f"{y}년 {m}월 {n}일"
    month = MONTHS[locale][m-1]
    if locale == "en":
        suffix = "th" if 11 <= n % 100 <= 13 else {1:"st",2:"nd",3:"rd"}.get(n % 10, "th")
        return f"{n}{suffix} {month} {y}"
    if locale == "de":
        return f"{n}. {month} {y}"
    if locale == "es":
        return f"{n} de {month} de {y}"
    if locale == "uk":
        return f"{n} {month} {y} року"
    return f"{n} {month} {y}"

def refresh(old, new, packs):
    """Return a complete dict of refreshed packs, or None for any non-date change.
    Existing source hash, all old slots, all new slots and numeric invariants must pass.
    Never mutate caller's packs or write a partial set."""
    if old == new:
        return None
    old_stamps, new_stamps = list(STAMP.finditer(old)), list(STAMP.finditer(new))
    if len(old_stamps) != 1 or len(new_stamps) != 1:
        return None
    a, b = old_stamps[0], new_stamps[0]
    old_date, new_date = a[2], b[2]
    if a[4] != label(old_date, "en") or b[4] != label(new_date, "en"):
        return None
    if date.fromisoformat(new_date) <= date.fromisoformat(old_date):
        return None
    # Exactly one checked-date substitution. No other visible text, link, card,
    # attribute or HTML structure can differ.
    if old[:a.start()] + b[0] + old[a.end():] != new:
        return None
    if set(packs) != LOCALES:
        return None
    before, after = extract(old), extract(new)
    updated = {}
    for locale, p in packs.items():
        if p.get("locale") != locale:
            return None
        try:
            render(old,p)  # verifies exact old source hash and complete approved slots
            targets = dict(p["translations"])
            # Identical date texts may already be present in another reviewed slot.
            # Reuse any exact existing translation, preserving editorial review.
            targets.setdefault(key(b[4]), label(new_date,locale))
            if any(k not in targets for k in after["fields"]):
                return None
            candidate = dict(p, source_sha256=after["source_sha256"],
                             translations={k:targets[k] for k in after["fields"]})
            render(new,candidate)  # verifies all exact factual slots and metadata
            updated[locale] = candidate
        except (ValueError, KeyError, TypeError):
            return None
    return updated

def main():
    oldfile = Path(sys.argv[1])
    packsdir = Path(sys.argv[2])
    if not oldfile.is_file():
        return
    old = oldfile.read_text(encoding="utf-8")
    new = sys.stdin.read()
    packs = {p.stem:json.loads(p.read_text(encoding="utf-8"))
             for p in sorted(packsdir.glob("*.json"))}
    result = refresh(old, new, packs)
    if result is None:
        print("Jobs reviewed packs unchanged (not a verified date-only update).")
        return
    # All eight validated before any write. Normal filesystem errors abort the build.
    for locale,p in result.items():
        path = packsdir / (locale + ".json")
        path.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Refreshed eight reviewed Jobs date-only packs.")

if __name__ == "__main__":
    main()
