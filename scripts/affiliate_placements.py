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
DISCLOSURES={'': 'Links marked * are ads. We earn a commission on eligible purchases.', 'de': 'Mit * markierte Links sind Werbung. Für berechtigte Käufe erhalten wir eine Provision.', 'fr': 'Les liens marqués * sont publicitaires. Nous percevons une commission sur les achats éligibles.', 'es': 'Los enlaces marcados con * son publicidad. Recibimos una comisión por las compras válidas.', 'it': 'I link contrassegnati con * sono pubblicitari. Riceviamo una commissione sugli acquisti idonei.', 'uk': 'Посилання із зірочкою * є рекламою. За відповідні покупки отримуємо комісію.', 'ja': '* 印のリンクは広告です。対象商品の購入に応じて紹介料を受け取ります。', 'ko': '* 표시 링크는 광고입니다. 적격 구매 시 수수료를 받습니다.', 'zh-cn': '标有 * 的链接为广告。符合条件的购买会为我们带来佣金。'}

COMPACT={'': ('Give every account a different password', 'NordPass creates and stores unique passwords. A free plan is available.'), 'de': ('Ein eigenes Passwort für jedes Konto', 'NordPass erstellt und speichert individuelle Passwörter. Eine kostenlose Version ist verfügbar.'), 'fr': ('Un mot de passe différent pour chaque compte', 'NordPass crée et conserve des mots de passe uniques. Une version gratuite est disponible.'), 'es': ('Una contraseña distinta para cada cuenta', 'NordPass crea y guarda contraseñas únicas. Hay una versión gratuita.'), 'it': ('Una password diversa per ogni account', 'NordPass crea e conserva password uniche. È disponibile una versione gratuita.'), 'uk': ('Окремий пароль для кожного акаунта', 'NordPass створює й зберігає унікальні паролі. Є безкоштовна версія.'), 'ja': ('アカウントごとに異なるパスワードを', 'NordPassは固有のパスワードを作成・保存します。無料プランもあります。'), 'ko': ('계정마다 다른 비밀번호를 사용하세요', 'NordPass는 고유한 비밀번호를 생성하고 저장합니다. 무료 플랜도 있습니다.'), 'zh-cn': ('每个账户使用不同的密码', 'NordPass 可生成并保存独立密码，提供免费版本。')}

AD_LABEL={'': 'Ad', 'de': 'Werbung', 'fr': 'Publicité', 'es': 'Publicidad', 'it': 'Pubblicità', 'uk': 'Реклама', 'ja': '広告', 'ko': '광고', 'zh-cn': '广告'}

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

def nordpass(raw,locale):
    if 'data-nordpass-end="true"' in raw:return raw
    m=re.search(r'<section class="affiliate-card"[^>]*>.*?</section>',raw,re.S)
    assert m and raw.count('data-affiliate="nordpass"')==1
    card=m[0]
    _,body=COMPACT[locale]
    cta=re.search(r'<a\b[^>]*data-affiliate="nordpass"[^>]*>.*?</a>',card,re.S)
    assert cta and NORD_HREF in cta[0] and 'data-placement="article-inline"' in cta[0]
    link=cta[0].replace('class="affiliate-cta" ','')
    card=f'<section class="affiliate-card affiliate-compact" aria-label="{esc(AD_LABEL[locale])}"><p><strong class="affiliate-label">{esc(AD_LABEL[locale])} · NordPass</strong><br>{esc(body)} <span class="affiliate-direct">{link}</span></p></section>'
    raw=raw[:m.start()]+raw[m.end():]
    raw,n=re.subn(r'<p class="affiliate-disclosure">.*?</p>',lambda _:f'<p class="affiliate-disclosure">{esc(DISCLOSURES[locale])}</p>',raw,count=1,flags=re.S)
    assert n==1
    content=Content(raw)
    paras=[b for b in content.blocks if b[0]=="p"]
    assert len(paras)>=8
    raw=place(raw,paras[2][2],card)
    content=Content(raw)
    # The late placement is just a clearly labelled link, not another large card.
    late_link=cta[0].replace('class="affiliate-cta" ','').replace('data-placement="article-inline"','data-placement="article-end"')
    late=f'<p class="affiliate-end-link" data-nordpass-end="true"><strong>{esc(AD_LABEL[locale])}</strong> · {late_link}</p>'
    raw=place(raw,content.end,late)
    return add_css(raw)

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
    raw=raw[:m.start(2)]+json.dumps(table,separators=(",",":"))+raw[m.end(2):]
    # Preserve existing Nordic inline event metadata and allow the new late placement.
    old='link.dataset.placement !== "article-inline") return;'
    new='!["article-inline","article-end"].includes(link.dataset.placement)) return;'
    if old in raw:raw=raw.replace(old,new,1)
    else:assert new in raw
    old='advertiser: "nordpass", placement: "article-inline", language:'
    new='advertiser: "nordpass", placement: link.dataset.placement, language:'
    if old in raw:raw=raw.replace(old,new,1)
    else:assert new in raw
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
    css=""".content .affiliate-card.affiliate-compact{background:transparent;color:inherit;padding:.45rem 0 .45rem .85rem;border-radius:0;border-left:2px solid var(--line);margin:1.25rem 0}
.content .affiliate-card.affiliate-compact p{color:inherit;margin:0;font-size:inherit;line-height:1.55}
.content .affiliate-card.affiliate-compact .affiliate-label{color:inherit;opacity:1;font-size:.78rem;font-weight:700;letter-spacing:.01em}
.content .affiliate-card.affiliate-compact a{color:inherit;font-weight:600;text-decoration:underline;text-underline-offset:.12em}
.content .affiliate-end-link{border-top:1px solid var(--line);padding-top:.65rem;margin-top:1rem;font-size:.9rem}
.content .affiliate-end-link a:focus-visible,.content .affiliate-compact a:focus-visible{outline:3px solid #a65338;outline-offset:3px}
"""
    (site/"assets/affiliate-placements.css").write_text(css,encoding="utf-8")
    print("Affiliate placements: 9 compact NordPass pages; jAlbum suppressed across 9 portfolio pages")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--site",type=Path,required=True);a=p.parse_args();run(a.site)

