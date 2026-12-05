"""Install a static-site content policy before any scripts run."""
from argparse import ArgumentParser
from pathlib import Path
import re

POLICY = (
    "base-uri 'none'; object-src 'none'; form-action 'self'; "
    "script-src 'self' https://www.googletagmanager.com "
    "'sha256-tlwxaTTHlov2tvc2LN0zLv13GU0AKOBXspVPexjwkmI='"
)
CHARSET = re.compile(r'<meta\s+charset\s*=\s*["\']?utf-8["\']?\s*/?>', re.I)
HEAD = re.compile(r'<head(?:\s[^>]*)?>', re.I)
SECURITY_META = (
    f'<meta http-equiv="Content-Security-Policy" content="{POLICY}">'
    '<meta name="referrer" content="strict-origin-when-cross-origin">'
)

def apply(html: str) -> str:
    if SECURITY_META in html:
        return html
    head = HEAD.search(html)
    if not head:
        raise ValueError("Public page has no head")
    charset = CHARSET.match(html, head.end() + len(html[head.end():]) - len(html[head.end():].lstrip()))
    point = charset.end() if charset else head.end()
    return html[:point] + "\n" + SECURITY_META + "\n" + html[point:]

if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--site", type=Path, required=True)
    args = parser.parse_args()
    pages = sorted(args.site.rglob("*.html"))
    if not pages:
        raise SystemExit("No public HTML to protect")
    for path in pages:
        original = path.read_text(encoding="utf-8")
        try:
            secured = apply(original)
        except ValueError as err:
            raise SystemExit(f"{path}: {err}") from err
        if original != secured:
            path.write_text(secured, encoding="utf-8")
    print(f"Public content policy verified on {len(pages)} HTML pages")
