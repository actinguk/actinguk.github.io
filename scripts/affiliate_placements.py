"""Place a compact one-click NordPass offer; suppress gated jAlbum advertising."""
import argparse,json,re
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from affiliate_editorial import LABELS,GALLERY,JALBUM_HREF,JALBUM_SLUG,JALBUM_COUNTRIES
from voice_sitemap import LANGS,filename,Page,BASE,prefix

NORD_SLUG="protect-your-online-identity-as-an-actor"
NORD_HREF="https://www.anrdoezrs.net/click-101970860-17262576"
EARLY="portfolio-inline"
LATE="portfolio-end"
DISCLOSURES={
    "": "We earn a commission on eligible purchases through the NordPass banner.",
    "de": "Für berechtigte Käufe über das NordPass-Banner erhalten wir eine Provision.",
    "fr": "Nous percevons une commission sur les achats éligibles via la bannière NordPass.",
    "es": "Recibimos una comisión por las compras válidas a través del banner de NordPass.",
    "it": "Riceviamo una commissione sugli acquisti idonei tramite il banner NordPass.",
    "uk": "За відповідні покупки через банер NordPass отримуємо комісію.",
    "ja": "NordPassのバナー経由で対象商品の購入があった場合、紹介料を受け取ります。",
    "ko": "NordPass 배너를 통한 적격 구매 시 수수료를 받습니다.",
    "zh-cn": "通过 NordPass 横幅完成符合条件的购买时，我们会获得佣金。",
}
BANNER_ALT={
    "": "NordPass makes it safe to be yourself. Get NordPass.",
    "de": "Mit NordPass geschützt sich selbst treu bleiben. NordPass sichern.",
    "es": "NordPass hace que ser tú mismo sea seguro. Consigue NordPass.",
    "fr": "Restez vous-même en toute sécurité avec NordPass. Optez pour NordPass.",
    "it": "Con NordPass puoi esprimerti in tutta sicurezza. Ottieni NordPass.",
    "uk": "З NordPass можна безпечно залишатися собою. Отримати NordPass.",
    "ja": "NordPassなら安心して自分らしくいられます。NordPassを入手。",
    "ko": "NordPass와 함께 안전하게 나 자신이 되세요. NordPass 이용하기.",
    "zh-cn": "NordPass 让你安全地做自己。获取 NordPass。",
}
# Use advertiser-issued locale art; the official English creative is the fallback
# where no matching original is available. Never edit or recreate the artwork.
def banner_locale(locale): return locale if locale in ("de","es","fr","it") else "en"
def banner(locale):
    img=f'/assets/affiliate/nordpass-generic-{banner_locale(locale)}-1200x628.png'
    return f'<div class="affiliate-banner"><a class="affiliate-banner-link" href="{NORD_HREF}" target="_blank" rel="sponsored noopener noreferrer" referrerpolicy="no-referrer" data-affiliate="nordpass" data-placement="article-banner"><img src="{img}" alt="{esc(BANNER_ALT[locale])}" width="1200" height="628" loading="lazy" decoding="async"></a></div>'


INLINE={'': 'One commercial option is {link}, which offers a free plan.', 'de': 'Eine kommerzielle Möglichkeit ist {link} mit einer kostenlosen Version.', 'fr': 'Parmi les solutions commerciales, {link} propose une formule gratuite.', 'es': 'Una opción comercial es {link}, que ofrece un plan gratuito.', 'it': 'Una soluzione commerciale è {link}, che offre un piano gratuito.', 'uk': 'Один із комерційних варіантів — {link}, у якого є безкоштовний план.', 'ja': '商用製品の一例は{link}で、無料プランもあります。', 'ko': '상용 서비스 중 하나로 {link}가 있으며, 무료 플랜도 제공합니다.', 'zh-cn': '商业工具之一是 {link}，提供免费版本。'}

def esc(x):return escape(x,quote=True)

class Content(HTMLParser):
    """Find direct editorial blocks and exact content-end offset without changing markup."""
    VOID={"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
    def __init__(self,raw):
        super().__init__(convert_charrefs=False)
        self.raw=raw; self.starts=[0]+[m.end() for m in re.finditer("\n",raw)]
        self.stack=[];self.content_depth=None;self.end=None;self.blocks=[]
        self.feed(raw);self.close()
        assert self.end is not None
    def position(self):
        line,col=self.getpos();return self.starts[line-1]+col
    def handle_starttag(self,tag,attrs):
        if tag in self.VOID:return
        at=self.position()
        classes=(dict(attrs).get("class") or "").split()
        if tag=="div" and "content" in classes:
            assert self.content_depth is None and self.end is None
            self.content_depth=len(self.stack)
        self.stack.append((tag,at))
    def handle_endtag(self,tag):
        if tag in self.VOID:return
        if not self.stack or self.stack[-1][0]!=tag:
            # The reviewed local guide templates have explicit balanced direct blocks.
            assert self.content_depth is None, (tag,self.stack[-3:])
            return
        _,at=self.stack.pop()
        depth=len(self.stack)
        if self.content_depth is not None:
            if depth==self.content_depth+1:
                end=self.raw.index(">",self.position())+1
                self.blocks.append((tag,at,end))
            elif depth==self.content_depth and tag=="div":
                self.end=self.position();self.content_depth=None

def place(raw, offset, block):return raw[:offset]+block+raw[offset:]

def add_css(raw):
    link='<link rel="stylesheet" href="/assets/affiliate-placements.css">'
    assert "</head>" in raw
    return raw if link in raw else raw.replace("</head>",link+"</head>",1)

# On monetised pages the only non-navigation click targets are approved offers.
def compact_citations(raw, locale):
    for host in ("www.ncsc.gov.uk", "www.equity.org.uk"):
        pattern=r'<a href="https://'+re.escape(host)+r'/[^"]+"[^>]*>([^<]+)</a>'
        raw,count=re.subn(pattern,r"\1",raw)
        assert count in (0,1),(locale,host,count)
    # Remove secondary callouts, not the site's header, breadcrumbs or footer.
    raw=re.sub(r'<aside class="side">.*?</aside>','',raw,count=1,flags=re.S)
    raw=re.sub(r'<section class="section">(?:(?!</section>).)*?<div class="links-grid">.*?</section>','',raw,count=1,flags=re.S)
    return raw

def nordpass(raw,locale):
    if 'class="affiliate-banner-link"' in raw:
        raw,n=re.subn(r'<p class="affiliate-disclosure">.*?</p>',lambda _:f'<p class="affiliate-disclosure">{esc(DISCLOSURES[locale])}</p>',raw,count=1,flags=re.S)
        assert n==1
        return compact_citations(raw,locale)
    if 'class="affiliate-inline-link"' in raw:
        # Support repeatable local checks against the previous production overlay.
        raw,n=re.subn(r'<a class="affiliate-inline-link"[^>]*>NordPass\*</a>','NordPass',raw,count=1)
        assert n==1
        already=True
    else:
        m=re.search(r'<section class="affiliate-card"[^>]*>.*?</section>',raw,re.S)
        assert m and raw.count('data-affiliate="nordpass"')==1
        raw=raw[:m.start()]+raw[m.end():]
        already=False
    raw,n=re.subn(r'<p class="affiliate-disclosure">.*?</p>',lambda _:f'<p class="affiliate-disclosure">{esc(DISCLOSURES[locale])}</p>',raw,count=1,flags=re.S)
    assert n==1
    content=Content(raw)
    paras=[b for b in content.blocks if b[0]=="p"]
    assert len(paras)==43, "The reviewed password-manager context changed"
    _,start,end=paras[15]
    assert raw[end-4:end]=="</p>"
    # Retain the existing copy and move the sole commercial click target into the banner.
    sentence=esc(INLINE[locale].format(link="NordPass"))
    if not already:
        raw=place(raw,end-4," "+sentence)
        end+=len(sentence)+1
    else:
        assert sentence in raw[start:end],locale
    raw=place(raw,end,"\n"+banner(locale)+"\n")
    assert raw.count('data-affiliate="nordpass"')==1
    return add_css(compact_citations(raw,locale))

def portfolio(raw,locale):
    # Paused: an ineligible or unknown buyer must not see an affiliate link.
    # A country selector is not an acceptable mobile experience.
    raw,n=re.subn(r'<aside class="side" data-jalbum-picker="true"[^>]*>.*?</aside>','',raw,count=1,flags=re.S)
    assert n==1 or 'data-jalbum-picker' not in raw
    raw=re.sub(r'<p class="affiliate-end-link" data-jalbum-eligible data-jalbum-slot="portfolio-end" hidden>.*?</p>','',raw,flags=re.S)
    raw=raw.replace('<script src="/assets/cj-jalbum-market.js" defer></script>','')
    assert 'data-jalbum-' not in raw and 'data-affiliate="jalbum"' not in raw and JALBUM_HREF not in raw
    return raw

def chooser():
    markets=json.dumps(list(JALBUM_COUNTRIES),separators=(",",":"))
    return """(() => {
  'use strict';
  const root = document.querySelector('[data-jalbum-picker]');
  if (!root) return;
  const picker = root.querySelector('[data-jalbum-country]'), unavailable = root.querySelector('[data-jalbum-unavailable]');
  const slots = Array.from(document.querySelectorAll('[data-jalbum-slot]')).map(node => ({node,link:node.querySelector('a[data-affiliate]')}));
  if (!picker || !unavailable || slots.length !== 2 || slots.some(s=>!s.link)) return;
  const eligibleMarkets = new Set("""+markets+""");
  const update = () => {
    const market = picker.value, eligible = eligibleMarkets.has(market);
    for (const {node,link} of slots) {
      node.hidden = !eligible;
      link.dataset.market = eligible ? market : '';
      if (eligible) link.setAttribute('href', '"""+JALBUM_HREF+"""');
      else link.removeAttribute('href');
    }
    unavailable.hidden = eligible;
  };
  picker.value = ''; update();
  picker.addEventListener('change', update);
})();\n"""

def analytics(raw):
    # No public jAlbum routes or click tracking while offer is paused.
    pattern=r'(const approved = )(\{.*?\})(;\n    const entry = )'
    m=re.search(pattern,raw,re.S);assert m
    table=json.loads(m[2])
    for path in list(table):
        if path.endswith('/guides/'+JALBUM_SLUG+'.html'):
            table[path]=[row for row in table[path] if row['advertiser']!='jalbum']
            if not table[path]:del table[path]
    for path in table:
        if path.endswith('/guides/'+NORD_SLUG+'.html'):
            for row in table[path]:
                if row['advertiser']=='nordpass':row['placement']='article-banner'
    raw=raw[:m.start(2)]+json.dumps(table,separators=(",",":"))+raw[m.end(2):]
    # Keep consented click attribution separate from the old text placement.
    raw=raw.replace('link.dataset.placement !== "article-inline"','link.dataset.placement !== "article-banner"')
    raw=raw.replace('advertiser: "nordpass", placement: "article-inline"','advertiser: "nordpass", placement: "article-banner"')
    return raw

def run(site):
    for locale in LANGS:
        for slug,transform in [(NORD_SLUG,nordpass),(JALBUM_SLUG,portfolio)]:
            route="/guides/"+slug+".html"
            p=filename(site,locale,route)
            raw=p.read_text(encoding="utf-8");seo=Page(raw)
            assert not seo.held and seo.canon==[BASE+prefix(locale)+route]
            updated=transform(raw,locale); after=Page(updated)
            assert after.canon==seo.canon and after.alts==seo.alts
            p.write_text(updated,encoding="utf-8")
    # The reviewed chooser remains available for potential future approved uses, but no public portfolio page loads it.
    p=site/"assets/analytics.js";p.write_text(analytics(p.read_text()),encoding="utf-8")
    css=""".content .affiliate-banner{margin:1.25rem 0 1.65rem;max-width:600px}
.content a.affiliate-banner-link{display:block;line-height:0;text-decoration:none}
.content a.affiliate-banner-link img{display:block;width:100%;height:auto;aspect-ratio:1200/628;border:0;margin:0}
.content a.affiliate-banner-link:focus-visible{outline:2px solid #a65338;outline-offset:3px}
"""
    (site/"assets/affiliate-placements.css").write_text(css,encoding="utf-8")
    print("Affiliate placements: 9 official NordPass banners; jAlbum suppressed across 9 portfolio pages")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--site",type=Path,required=True);a=p.parse_args();run(a.site)

