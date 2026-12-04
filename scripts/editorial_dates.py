#!/usr/bin/env python3
"""Format display ordinals as digits and speak them as English words."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

RULES = json.loads(Path(__file__).with_name("editorial-dates.json").read_text(encoding="utf-8"))
ORDINALS = RULES["ordinals"]
MONTH_NAMES = "January February March April May June July August September October November December".split()
MONTH = {m.lower(): m for m in MONTH_NAMES}
MONTH.update({m[:3].lower(): m for m in MONTH_NAMES})
MONTH["sept"] = "September"
WORDS = {v: i for entries in RULES.values() for i, v in enumerate(entries, 1)}
WORD_DAY = "|".join(re.escape(k).replace(r"\-", "[-‐‑ ]") for k in sorted(WORDS, key=len, reverse=True))
NUMBER_DAY = r"(?:(?:0?[1-9]|[12][0-9]|3[01])(?:st|nd|rd|th)?)"
DAY = r"(?:" + NUMBER_DAY + "|" + WORD_DAY + ")"
S = r"(?:[\s\u00a0\u202f]|&nbsp;|&#160;|&#x[aA]0;)"
MON = "(?:" + "|".join(sorted(MONTH, key=len, reverse=True)) + ")"
SEP = r"(?:" + S + r"*[-–—]" + S + r"*|" + S + r"+(?:to|and)" + S + r"+|," + S + r"*(?:and" + S + r"+)?)"
DAY_MATCH = re.compile(r"(?<![A-Za-z0-9])" + DAY + r"(?![A-Za-z0-9])", re.I)
UK_DATE = re.compile(
    r"(?<![A-Za-z0-9_./£€$@+:#-])(?P<days>" + DAY + "(?:" + SEP + DAY + r"){0,5})"
    + S + r"+(?:(?P<of>of)" + S + r"+)?(?P<month>" + MON + r")(?![A-Za-z0-9_-])", re.I
)
AFTER_DATE = re.compile(r"^(?:" + S + r")*(?:$|[,.;:!?()\]–—/]|\d{4}\b|(?:at|to|and|until|through|in|from)\b)", re.I)
BEFORE_DATE = re.compile(
    r"\b(?:on|by|from|between|since|until|through|before|after|dated|starts?|ends?|"
    r"opens?|closes?|runs?|returns?|releases?|launches?|begins?|published|updated|"
    r"premieres?|times?|dates?|tickets?)\s*[:·/|]?\s*$", re.I
)

NUMERIC_ORDINAL = re.compile(r"(?<![\w/£€$:#._@-])(?P<n>[1-9][0-9]{0,8})(?:st|nd|rd|th)(?!\w)", re.I)
RANK = re.compile(
    r"\b(?P<cue>(?:(?:came|finished|placed|ranked|ended up)\s+)(?:in\s+)?)"
    r"(?P<n>[1-9][0-9]{0,3})(?!\w|[.,:]\d)"
    r"(?=\s*(?:[.,;!?)]|$|(?:place|overall|in\s+the|out\s+of)\b))", re.I
)
PLACE = re.compile(r"(?<![\w/£€$:#._@-])(?P<n>[1-9][0-9]{0,3})(?=\s+place\b)", re.I)
OF_MONTH = re.compile(
    r"(?P<cue>\bthe\s+)(?P<n>[1-9]|[12][0-9]|3[01])(?=\s+of\s+(?:"
    + MON + r")\b)", re.I
)
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
ORDINAL_TENS = ["", "", "twentieth", "thirtieth", "fortieth", "fiftieth", "sixtieth", "seventieth", "eightieth", "ninetieth"]


def spell(n, *, ordinal=False):
    if n == 0:
        return "zeroth" if ordinal else "zero"
    if n <= len(ORDINALS):
        return (ORDINALS if ordinal else RULES["cardinals"])[n-1]
    if n < 100:
        tens, last = divmod(n, 10)
        if last:
            return TENS[tens] + "-" + spell(last, ordinal=ordinal)
        return (ORDINAL_TENS if ordinal else TENS)[tens]
    for scale, word in ((1000000,"million"), (1000,"thousand"), (100,"hundred")):
        if n >= scale:
            high, low = divmod(n, scale)
            lead = spell(high) + " " + word
            if not low:
                return lead + ("th" if ordinal else "")
            join = " and " if low < 100 else " "
            return lead + join + spell(low, ordinal=ordinal)


def suffix(n):
    return "th" if 11 <= n % 100 <= 13 else {1:"st",2:"nd",3:"rd"}.get(n % 10,"th")

NEXT_ENDPOINT = re.compile(r"^"+S+r"+to"+S+r"+(?:"+DAY+r")"+S+r"+(?:of"+S+r"+)?(?:"+MON+r")\b",re.I)
WITH_THE = re.compile(r"\bthe"+S+r"+$", re.I)
WORD_CENTURY = re.compile(r"(?<![\w-])(?P<word>"+WORD_DAY+r")(?=[- ‐‑]+centur(?:y|ies)\b)", re.I)

def normalise_text(text, *, speech=False, legacy=False):
    if speech and not legacy:
        text = normalise_text(text)

    def match(m):
        mon = m["month"]
        if not mon[0].isupper() or (legacy and m["of"]):
            return m[0]
        days = m["days"]
        tokens = list(DAY_MATCH.finditer(days))
        if not tokens:
            return m[0]
        left = text[max(0,m.start()-45):m.start()]
        right = text[m.end():]
        if not any(t[0][0].isdigit() or re.sub(r"[-‐‑ ]", "-", t[0].lower()) in ORDINALS for t in tokens):
            if not BEFORE_DATE.search(left) and not AFTER_DATE.match(right):
                return m[0]
        upper_label = mon.isupper() and (days.isupper() or not any(c.isalpha() for c in days))
        def convert(t):
            raw = t[0]
            key = re.sub(r"[-‐‑ ]", "-", raw.lower())
            n = int(re.match(r"\d+", raw)[0]) if raw[0].isdigit() else WORDS[key]
            word = ORDINALS[n-1] if speech else str(n) + suffix(n)
            if upper_label:
                return word.upper()
            if raw[0].isupper():
                return word.capitalize()
            return word
        changed = DAY_MATCH.sub(convert, days)
        if speech:
            spoken = []
            for i, token in enumerate(tokens):
                if i:
                    gap = days[tokens[i-1].end():token.start()]
                    spoken.append(" to " if re.fullmatch(r"\s*[-–—]\s*",gap) else gap)
                spoken.append(convert(token))
            changed = "".join(spoken)
            mon = MONTH[mon.lower()]
        gap = text[m.end("days"):m.start("month")]
        if not speech and not m["of"] and len(tokens)==1 and (WITH_THE.search(left) or NEXT_ENDPOINT.match(right)):
            gap = gap + ("OF" if upper_label else "of") + gap
        return changed + gap + mon
    text = UK_DATE.sub(match, text)
    def order(m):
        prefix = m.groupdict().get("cue") or ""
        n = int(m["n"])
        result = spell(n, ordinal=True) if speech else str(n)+suffix(n)
        if m[0].isupper():
            result = result.upper()
        return prefix + result
    text = NUMERIC_ORDINAL.sub(order, text)
    text = OF_MONTH.sub(order, text)
    text = RANK.sub(order, text)
    text = PLACE.sub(order, text)
    if not speech:
        def century(m):
            key = re.sub(r"[-‐‑ ]", "-", m["word"].lower())
            if key not in ORDINALS:
                return m[0]
            n = WORDS[key]
            return str(n)+suffix(n)
        text = WORD_CENTURY.sub(century,text)
    return text


SKIP = {
    "script", "style", "noscript", "code", "pre", "samp", "kbd", "textarea",
    "svg", "math", "template", "cite"
}
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}

class VisibleDates(HTMLParser):
    def __init__(self, html, *, audit=None):
        super().__init__(convert_charrefs=False)
        self.html = html
        self.starts = [0] + [p.end() for p in re.finditer("\n", html)]
        self.stack = []
        self.chunks = []
        self.result = []
        self.audit = audit
        self.feed(html)
        self.close()
        self.flush()

    def pos(self):
        l, c = self.getpos()
        return self.starts[l-1] + c

    def flush(self):
        if not self.chunks:
            return
        start, end = self.chunks[0][0], self.chunks[-1][1]
        old = self.html[start:end]
        new = normalise_text(old)
        if new != old:
            self.result.append((start,end,new))
            if self.audit is not None:
                for before, after in zip(UK_DATE.finditer(old), UK_DATE.finditer(new)):
                    if before[0] != after[0]:
                        self.audit.append((before[0],after[0],old[max(0,before.start()-24):before.end()+28]))
        self.chunks.clear()

    def handle_starttag(self, tag, attrs):
        self.flush()
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.flush()

    def handle_endtag(self, tag):
        self.flush()
        if tag in self.stack:
            del self.stack[len(self.stack)-1-self.stack[::-1].index(tag):]

    def handle_comment(self, data):
        self.flush()

    def chunk(self, start, end):
        if "body" not in self.stack or SKIP.intersection(self.stack):
            return
        if self.chunks and self.chunks[-1][1] != start:
            self.flush()
        self.chunks.append((start,end))

    def handle_data(self, text):
        p = self.pos()
        self.chunk(p,p+len(text))

    def handle_entityref(self, name):
        p = self.pos()
        end = p+len(name)+1
        self.chunk(p,end+(self.html[end:end+1]==";"))

    def handle_charref(self, name):
        p = self.pos()
        end = p+len(name)+2
        self.chunk(p,end+(self.html[end:end+1]==";"))

    def render(self):
        if not self.result:
            return self.html
        parts = []
        prev = 0
        for a,b,new in self.result:
            parts.extend((self.html[prev:a],new))
            prev=b
        return "".join(parts)+self.html[prev:]


def normalise_html(text, *, audit=None):
    return VisibleDates(text,audit=audit).render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--site", type=Path)
    mode.add_argument("--stdin-json", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--audit", type=Path)
    args=parser.parse_args()
    if args.stdin_json:
        v=json.load(sys.stdin)
        if not isinstance(v,list) or any(not isinstance(i,str) for i in v):
            raise SystemExit("Expected an array of strings")
        print(json.dumps([normalise_text(i) for i in v], ensure_ascii=False))
        return
    files=[p for p in sorted(args.site.rglob("*.html")) if not p.is_symlink() and not set(p.relative_to(args.site).parts[:-1]).intersection({".git",".github","preview","templates","scripts","_site","statistics"})]
    if not files:
        raise SystemExit("No public HTML files found")
    changed=0
    rows=[]
    for p in files:
        old=p.read_text(encoding="utf-8")
        examples=[]
        new=normalise_html(old,audit=examples if args.audit else None)
        if new==old:
            continue
        changed+=1
        if args.audit:
            rows.extend((str(p.relative_to(args.site)),*row) for row in examples)
        if not args.check:
            p.write_text(new,encoding="utf-8")
    if args.audit:
        args.audit.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Editorial dates: checked {len(files)} HTML pages; {changed} {'require updates' if args.check else 'updated'}.")
    if changed and args.check:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
