#!/usr/bin/env python3
"""Read-only post-deployment HTTP/TLS, CSS and sitemap checks."""
from pathlib import re
import Path
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from concurrent.futures import ThreadPoolExecutor
import os, socket, ssl, time, xml.etree.ElementTree as ET, re, sys
ROOT=Path(__file__).resolve().parents[1]
BASE="https://actinguk.com"
UA="ActingUK-Deployment-Check/1.0"
ctx=ssl.create_default_context()
def fetch(url,ua=UA):
    with urlopen(Request(url,headers={"User-Agent":ua,"Cache-Control":"no-cache"}),timeout=20,context=ctx) as r:
        return r.status,r.geturl(),r.headers.get("Content-Type",""),r.read()
class PublishedPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonicals = []
        self.analytics = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link" and "canonical" in (attrs.get("rel") or "").lower().split():
            self.canonicals.append(attrs.get("href"))
        if tag == "script" and re.fullmatch(r"/assets/analytics(?:-[a-f0-9]{16})?\.js", attrs.get("src") or ""):
            self.analytics += 1

def check(url):
    for attempt in range(2):
        try:
            status,final,ctype,body=fetch(url)
            if status!=200 or not final.startswith(BASE+"/"): return f"Unexpected HTTP response {status} {final}"
            if "text/html" not in ctype: return f"Not HTML: {ctype}"
            page=PublishedPage()
            page.feed(body.decode("utf-8","replace"))
            page.close()
            if page.canonicals != [url]: return f"Incorrect live canonical: {page.canonicals!r}"
            if page.analytics != 1: return f"Expected one shared analytics script, found {page.analytics}"
            return None
        except Exception as e:
            if attempt: return str(e)
            time.sleep(1)

print("DNS:",sorted({x[4][0] for x in socket.getaddrinfo("actinguk.com",443)}))
expected=(ROOT/"sitemap.xml").read_bytes()
expected_sha=os.environ.get("SITE_RELEASE_SHA")
if expected_sha and not re.fullmatch(r"[0-9a-f]{40}",expected_sha):
    sys.exit("SITE_RELEASE_SHA must be a complete commit SHA")
marker=BASE+"/release-id.txt"
if expected_sha: marker += "?commit="+expected_sha
def deployed_sha():
    _,_,_,body=fetch(marker)
    return body.decode("ascii").strip()

# The published HTML is normalised and can differ byte-for-byte from the source.
# Wait for the artifact's commit marker and sitemap instead of comparing HTML.
for attempt in range(12):
    try:
        if expected_sha and deployed_sha()!=expected_sha:
            print("Waiting for the expected Pages release",attempt+1)
        else:
            _,_,_,body=fetch(BASE+"/sitemap.xml")
            if body==expected: break
            print("Waiting for the matching sitemap",attempt+1)
    except Exception as e: print("Live deployment attempt",attempt+1,str(e))
    time.sleep(10)
else:
    sys.exit("Expected deployment not available over verified HTTPS")
for u in ["http://actinguk.com/","https://www.actinguk.com/","http://www.actinguk.com/","https://actinguk.github.io/"]:
    try:
        status,final,_,_=fetch(u); print("Redirect",u,"=>",status,final)
        if not final.startswith(BASE+"/"): print("WARN unexpected redirect target")
    except Exception as e: print("WARN redirect check",u,str(e))
for p in ["/assets/article.css","/assets/index.css","/assets/index.js","/robots.txt"]:
    status,final,ctype,body=fetch(BASE+p)
    print("Asset",p,status,ctype,len(body))
    if p.endswith(".css") and ("text/css" not in ctype or b"var(--paper)" not in body): sys.exit("Stylesheet not delivered correctly: "+p)
    if p=="/robots.txt" and b"Sitemap: https://actinguk.com/sitemap.xml" not in body: sys.exit("Live robots sitemap incorrect")
ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
urls=[e.text for e in ET.fromstring(expected).findall(".//s:loc",ns)]
with ThreadPoolExecutor(max_workers=8) as pool:
    results=list(pool.map(check,urls))
errors=[(u,e) for u,e in zip(urls,results) if e]
print("Live HTTPS crawl:",len(urls),"URLs;",len(errors),"errors.")
for u,e in errors: print("ERROR",u,e)
for ua in ["Googlebot","bingbot","OAI-SearchBot","Claude-SearchBot"]:
    try:
        status,final,ctype,body=fetch(BASE+"/",ua); print("Crawler user-agent smoke check",ua,status,final,len(body))
        if status!=200 or b"Acting UK" not in body: errors.append((ua,"unexpected response"))
    except Exception as e: errors.append((ua,str(e))); print("ERROR",ua,str(e))
# A genuine missing URL should return an HTTP 404.
try:
    status,_,_,_=fetch(BASE+"/this-page-does-not-exist-seo-check/")
    errors.append(("404", f"unexpected HTTP {status}"))
    print("ERROR missing URL returned",status)
except HTTPError as e:
    print("404 check",e.code)
    if e.code!=404: errors.append(("404",str(e.code)))
if expected_sha and deployed_sha()!=expected_sha:
    errors.append(("release", "another commit replaced the expected Pages deployment during verification"))
    print("ERROR live release changed during verification")
sys.exit(bool(errors))
