"""Reposition approved NordPass and jAlbum offers after the reviewed locale build."""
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
"": "The links marked with an asterisk (*) are advertising. Acting UK earns a commission on eligible purchases through these links. Buying is optional.",
"de":"Die mit einem Sternchen (*) gekennzeichneten Links sind Werbung. Acting UK erhält Provision für berechtigte Käufe über diese Links. Ein Kauf ist freiwillig.",
"fr":"Les liens marqués d’un astérisque (*) sont publicitaires. Acting UK perçoit une commission sur les achats éligibles via ces liens. L’achat est facultatif.",
"es":"Los enlaces marcados con un asterisco (*) son publicidad. Acting UK recibe una comisión por las compras válidas a través de estos enlaces. Comprar es opcional.",
"it":"I link contrassegnati con un asterisco (*) sono pubblicitari. Acting UK riceve una commissione sugli acquisti idonei tramite questi link. L’acquisto è facoltativo.",
"uk":"Посилання, позначені зірочкою (*), є рекламою. Acting UK отримує комісію за покупки, що відповідають умовам, через ці посилання. Купувати необов’язково.",
"ja":"アスタリスク（*）の付いたリンクは広告です。これらのリンクから対象商品が購入された場合、Acting UKは紹介料を受け取ります。購入は任意です。",
"ko":"별표(*)가 표시된 링크는 광고입니다. 해당 링크를 통해 적격 구매가 발생하면 Acting UK는 수수료를 받습니다. 구매는 선택 사항입니다.",
"zh-cn":"带星号（*）的链接是广告。通过这些链接完成符合条件的购买时，Acting UK 将获得佣金。购买完全自愿。",
}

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
    cta=re.search(r'<a\b[^>]*data-affiliate="nordpass"[^>]*>.*?</a>',card,re.S)
    assert cta and NORD_HREF in cta[0] and 'data-placement="article-inline"' in cta[0]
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
    late=f'<p class="affiliate-end-link" data-nordpass-end="true"><strong>{esc(LABELS[locale][6])}</strong> · {late_link}</p>'
    raw=place(raw,content.end,late)
    return add_css(raw)

def portfolio(raw,locale):
    if 'data-jalbum-slot="portfolio-end"' in raw:return raw
    m=re.search(r'<aside class="side" data-jalbum-picker="true"[^>]*>.*?</aside>',raw,re.S)
    assert m and raw.count("data-jalbum-picker")==1 and raw.count("data-jalbum-country")==1
    primary=m[0].replace('<p data-jalbum-eligible hidden>','<p data-jalbum-eligible data-jalbum-slot="portfolio-inline" hidden>')
    assert primary!=m[0] and 'href="' + JALBUM_HREF + '"' not in primary
    raw=raw[:m.start()]+raw[m.end():]
    content=Content(raw)
    lists=[b for b in content.blocks if b[0]=="ol"]
    # The five-step list is one coherent introduction; never break its numbering.
    assert len(lists)==1
    raw=place(raw,lists[0][2],primary)
    content=Content(raw)
    label=LABELS[locale];cta=GALLERY[locale][2]
    late=f'<p class="affiliate-end-link" data-jalbum-eligible data-jalbum-slot="portfolio-end" hidden><strong>{esc(label[6])} · jAlbum</strong> · <a target="_blank" rel="sponsored noopener noreferrer" referrerpolicy="no-referrer" data-affiliate="jalbum" data-placement="portfolio-end" data-market="">{esc(cta)}</a></p>'
    raw=place(raw,content.end,late)
    return add_css(raw)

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
    # Duplicate only the existing verified jAlbum allowlist rows, never invent an offer.
    pattern=r'(const approved = )(\{.*?\})(;\n    const entry = )'
    m=re.search(pattern,raw,re.S);assert m
    table=json.loads(m[2]);count=0
    for path,rows in table.items():
        if not path.endswith('/guides/'+JALBUM_SLUG+'.html'):continue
        verified=[x for x in rows if x["advertiser"]=="jalbum" and x["placement"]==EARLY]
        assert len(verified)==len(JALBUM_COUNTRIES)
        assert all(x["href"]==JALBUM_HREF for x in verified)
        assert {x["market"] for x in verified}==set(JALBUM_COUNTRIES)
        for x in verified:
            dup={**x,"placement":LATE}
            if dup not in rows:rows.append(dup)
        count+=1
    assert count==len(LANGS)
    raw=raw[:m.start(2)]+json.dumps(table,separators=(",",":"))+raw[m.end(2):]
    old='document.querySelector("[data-jalbum-eligible]")?.hidden !== false'
    new='document.querySelector(\'[data-jalbum-slot="\'+entry.placement+\'"]\')?.hidden !== false'
    if old in raw:raw=raw.replace(old,new,1)
    else:assert new in raw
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
    (site/"assets/cj-jalbum-market.js").write_text(chooser(),encoding="utf-8")
    p=site/"assets/analytics.js";p.write_text(analytics(p.read_text()),encoding="utf-8")
    css=""".content [data-jalbum-picker]{margin:1.5rem 0;max-width:100%}
.content [data-jalbum-picker] select{max-width:100%;min-height:44px}
.content [data-jalbum-picker] a[data-affiliate]{display:inline-block;background:#193548;color:white;padding:11px 16px;border-radius:3px;font-weight:700;text-decoration:none;line-height:1.5}
.content .affiliate-end-link{border-top:1px solid var(--line);padding-top:1rem;margin-top:1.5rem;font-size:.95rem}
.content [data-jalbum-slot][hidden]{display:none!important}
.content [data-jalbum-picker] a:focus-visible,.content .affiliate-end-link a:focus-visible{outline:3px solid #a65338;outline-offset:3px}
"""
    (site/"assets/affiliate-placements.css").write_text(css,encoding="utf-8")
    print("Affiliate placements: 18 localized pages, 2 optional placements per existing advertiser")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--site",type=Path,required=True);a=p.parse_args();run(a.site)

