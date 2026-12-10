"""Produce a deterministic translation backlog; no calls, writes or deploys."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from inventory import ORIGIN, inventory, source_path

LOCALES = ("de", "fr", "es", "ko", "zh-cn", "ja", "it")
VERSION = 1
HEX = re.compile(r"[0-9a-f]{64}")
STATES = {"draft", "reviewed"}

def read_manifest(path):
    """Map (route, locale) to source fingerprint and editorial review status."""
    if path is None:
        return {}
    with Path(path).open(encoding="utf-8") as stream:
        d = json.load(stream)
    if not isinstance(d, dict) or d.get("schema") != VERSION or not isinstance(d.get("records"), list):
        raise ValueError("Unsupported translation manifest")
    out = {}
    for rec in d["records"]:
        if not isinstance(rec, dict):
            raise ValueError("Invalid translation record")
        route, locale, digest, state = (rec.get(k) for k in ("route","locale","source_sha256","status"))
        if not all(isinstance(v, str) for v in (route, locale, digest, state)):
            raise ValueError("Invalid translation record types")
        if source_path(ORIGIN+route) is None or locale not in LOCALES or not HEX.fullmatch(digest) or state not in STATES:
            raise ValueError(f"Invalid translation record: {route} / {locale}")
        key = (route, locale)
        if key in out:
            raise ValueError(f"Duplicate translation record: {route} / {locale}")
        out[key] = rec
    return out

def make_queue(root, records, strict=True):
    root = Path(root).resolve()
    inv = inventory(root)
    if strict and (inv["duplicates"] or inv["excluded"] or not inv["entries"]):
        raise ValueError("Canonical inventory failed validation; no translation queue generated")
    counts = Counter(dict.fromkeys(("missing","stale","needs_review","current"), 0))
    pending = []
    live_routes = set()
    for entry in inv["entries"]:
        route = entry["route"]
        live_routes.add(route)
        source_sha = sha256((root / entry["file"]).read_bytes()).hexdigest()
        for locale in LOCALES:
            cached = records.get((route, locale))
            if not cached:
                state = "missing"
            elif cached["source_sha256"] != source_sha:
                state = "stale"
            elif cached["status"] != "reviewed":
                state = "needs_review"
            else:
                state = "current"
            counts[state] += 1
            if state != "current":
                pending.append({"state":state, "route":route,"locale":locale,"source_file":entry["file"],
                                "source_sha256":source_sha,"lastmod":entry["lastmod"]})
    # Structural priorities; recent pages sort ahead within each priority. Blank or malformed dates
    # sort after valid dates and never alter eligibility.
    def rank(item):
        r = item["route"]
        raw = item["lastmod"] or ""
        date = int(raw[:10].replace("-", "")) if re.match(r"^\d{4}-\d{2}-\d{2}(?:$|T)",raw) else 0
        group = 0 if r in {"/","/guides/actor-calendar/","/casting-opportunities/","/privacy/"} else 1 if r.startswith(("/news/","/london-fringe-theatre/")) else 2
        return (group, -date, r, LOCALES.index(item["locale"]))
    return {"schema":VERSION,"source_pages":len(live_routes),"counts":dict(counts),
            "pending":sorted(pending,key=rank),
            "retired_records":[{"route":r,"locale":l} for r,l in sorted(records) if r not in live_routes],
            "inventory_issues":{"excluded":inv["excluded"],"duplicates":inv["duplicates"]}}

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("site", type=Path)
    cli.add_argument("--manifest", type=Path)
    cli.add_argument("--summary", action="store_true")
    args = cli.parse_args()
    out = make_queue(args.site,read_manifest(args.manifest))
    if args.summary:
        del out["pending"]
    print(json.dumps(out,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
