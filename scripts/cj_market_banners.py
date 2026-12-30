"""Reviewed original CJ creatives, automatically limited to eligible countries."""
import json,re
from html import escape
from voice_sitemap import LANGS,filename,Page,BASE,prefix
OFFERS={
 'wondershare':dict(href='https://www.anrdoezrs.net/click-101970860-17234742',image='wondershare-pdf-privacy-17234742.png',width=300,height=250,countries=['GB'],alt='Wondershare PDFelement – protect your PDFs, protect your privacy'),
 'pressrelease':dict(href='https://www.tkqlhce.com/click-101970860-10754734',image='pressrelease-10754734.jpg',width=200,height=200,countries=['GB','US','CA'],alt='24-7PressRelease.com — press release distribution'),
 'filmora':dict(href='https://www.anrdoezrs.net/click-101970860-17372586',image='filmora16-17372586.png',width=600,height=448,countries=['GB'],alt='Wondershare Filmora 16 — Edit as an Expert with Filmora & AI',expires='2027-01-26T00:00:00Z'),
 'corel':dict(href='https://www.dpbolvw.net/click-101970860-10726054',image='corel-10726054.jpg',width=300,height=250,countries=['US','CA'],alt='Corel — creative software'),
}
ROUTES={
 '/guides/headshots-cvs-and-showreels.html':('wondershare','article'),
 '/share-your-news/':('pressrelease','form'),
 '/guides/self-tape-editing-and-compression.html':('corel','article'),
 '/casting-opportunities/':('corel','jobs'),
}
PDF_ALT={
 '':'Wondershare PDFelement – protect your PDFs, protect your privacy',
 'de':'Wondershare PDFelement – schütze deine PDF-Dateien und Privatsphäre',
 'fr':'Wondershare PDFelement – protégez vos PDF et votre vie privée',
 'es':'Wondershare PDFelement – protege tus PDF y tu privacidad',
 'it':'Wondershare PDFelement – proteggi i PDF e la tua privacy',
 'uk':'Wondershare PDFelement — захист PDF та приватності',
 'ja':'Wondershare PDFelement – PDFとプライバシーを保護',
 'ko':'Wondershare PDFelement – PDF 문서와 개인정보 보호',
 'zh-cn':'Wondershare PDFelement – 保护 PDF，保护隐私',
}
PRIVACY={
 '':'On selected pages we use an approximate country code from our existing Cloudflare service solely to show offers available in that market. This feature does not store the country, IP address or a visitor identifier. If you follow an affiliate link, the advertiser or affiliate network may receive referral information and pay us a commission.',
 'de':'Auf ausgewählten Seiten verwenden wir einen ungefähren Ländercode unseres bestehenden Cloudflare-Dienstes nur zur Anzeige verfügbarer Angebote. Diese Funktion speichert weder das Land noch die IP-Adresse oder eine Besucherkennung. Wenn Sie einem Partnerlink folgen, kann der Anbieter oder das Partnernetzwerk Empfehlungsdaten erhalten und uns eine Provision zahlen.',
 'fr':'Sur certaines pages, nous utilisons le code pays approximatif de notre service Cloudflare existant uniquement pour afficher les offres disponibles dans ce pays. Cette fonction ne conserve ni le pays, ni l’adresse IP, ni un identifiant de visiteur. Si vous suivez un lien affilié, l’annonceur ou le réseau peut recevoir des informations de provenance et nous verser une commission.',
 'es':'En determinadas páginas usamos un código de país aproximado de nuestro servicio Cloudflare existente solo para mostrar ofertas disponibles en ese mercado. Esta función no almacena el país, la dirección IP ni un identificador de visitante. Si sigues un enlace de afiliación, el anunciante o la red puede recibir información de referencia y pagarnos una comisión.',
 'it':'In alcune pagine usiamo un codice paese approssimativo del nostro servizio Cloudflare esistente solo per mostrare le offerte disponibili in quel mercato. Questa funzione non conserva il paese, l’indirizzo IP o un identificativo del visitatore. Seguendo un link affiliato, l’inserzionista o la rete può ricevere informazioni sul referral e pagarci una commissione.',
 'uk':'На окремих сторінках ми використовуємо приблизний код країни від нашого наявного сервісу Cloudflare лише для показу доступних у цьому регіоні пропозицій. Ця функція не зберігає країну, IP-адресу чи ідентифікатор відвідувача. Якщо ви перейдете за партнерським посиланням, рекламодавець або партнерська мережа може отримати дані про перехід і виплатити нам комісію.',
 'ja':'一部のページでは、既存のCloudflareサービスから取得したおおよその国コードを、対象地域で利用可能なサービスの表示にのみ使用します。この機能は国、IPアドレス、訪問者識別子を保存しません。アフィリエイトリンクを開くと、広告主またはネットワークが紹介情報を受け取り、当サイトに手数料を支払う場合があります。',
 'ko':'일부 페이지에서는 기존 Cloudflare 서비스의 대략적인 국가 코드를 해당 지역에서 이용 가능한 상품을 표시하는 데만 사용합니다. 이 기능은 국가, IP 주소 또는 방문자 식별자를 저장하지 않습니다. 제휴 링크를 따라가면 광고주 또는 제휴 네트워크가 추천 정보를 받아 당사에 수수료를 지급할 수 있습니다.',
 'zh-cn':'在部分页面上，我们仅使用现有 Cloudflare 服务提供的大致国家代码来显示该市场可用的优惠。此功能不保存国家、IP 地址或访客标识符。如果您点击联盟链接，广告商或联盟网络可能收到推荐信息并向我们支付佣金。',
}
def esc(t):return escape(t,quote=True)
def banner(locale,name,mode):
    o=OFFERS[name]
    alt=PDF_ALT[locale] if name=='wondershare' else o['alt']
    placement='article-banner' if mode=='article' else 'directory-banner'
    expiry=f' data-cj-expires="{o["expires"]}"' if o.get('expires') else ''
    return f'<div class="cj-market-banner" data-cj-market-banner="{name}" data-cj-mode="{mode}" data-cj-countries="{",".join(o["countries"])}" data-cj-placement="{placement}"{expiry} hidden><template><a class="affiliate-banner-link" data-cj-href="{esc(o["href"])}" target="_blank" rel="sponsored noopener noreferrer" referrerpolicy="no-referrer"><img src="/assets/affiliate/{o["image"]}" alt="{esc(alt)}" width="{o["width"]}" height="{o["height"]}" loading="eager" decoding="async"></a></template></div>'
def insert(raw,locale,route,Content):
    name,mode=ROUTES[route]
    block=banner(locale,name,mode)
    if route=="/guides/self-tape-editing-and-compression.html":
        block+="\n"+banner(locale,"filmora",mode)
    if mode=='form':
        m=re.search(r'<p id="status"[^>]*>.*?</p>',raw,re.S);assert m,route
        offset=m.end()
    elif mode=='jobs':
        ends=list(re.finditer(r'</section>',raw));assert len(ends)>=2,route
        offset=ends[1].end()
    elif name=='wondershare':
        c=Content(raw)
        steps=[b for b in c.blocks if b[0]=='ol']
        assert len(steps)==1 and len(re.findall(r'<li(?:\s[^>]*)?>',raw[steps[0][1]:steps[0][2]]))==5,(locale,route)
        index=c.blocks.index(steps[0])
        assert index>0 and c.blocks[index-1][0]=='h2' and index+1<len(c.blocks) and c.blocks[index+1][0]=='h2',(locale,route)
        offset=steps[0][2]
    else:
        c=Content(raw);paras=[b for b in c.blocks if b[0]=='p']
        assert paras,(locale,route)
        offset=paras[min(2,len(paras)-1) if name=='corel' else 0][2]
    assert 'data-cj-market-banner=' not in raw,route
    raw=raw[:offset]+'\n'+block+'\n'+raw[offset:]
    css='<link rel="stylesheet" href="/assets/cj-market-banners.css">'
    if css not in raw:raw=raw.replace('</head>',css+'</head>',1)
    raw=raw.replace('</body>','<script src="/assets/cj-market-banners.js" defer></script></body>',1)
    return raw
def run(site,Content):
    table={}
    for route,(name,mode) in ROUTES.items():
        for locale in LANGS:
            if mode=='form' and locale:continue # form exists in English only
            p=filename(site,locale,route)
            raw=p.read_text(encoding='utf-8');seo=Page(raw)
            assert not seo.held and seo.canon==[BASE+prefix(locale)+route],(locale,route,seo.canon)
            updated=insert(raw,locale,route,Content);after=Page(updated)
            assert after.canon==seo.canon and after.alts==seo.alts
            p.write_text(updated,encoding='utf-8')
            o=OFFERS[name]
            table[prefix(locale)+route]=[dict(href=o['href'],advertiser=name,placement='article-banner' if mode=='article' else 'directory-banner',market=country) for country in o['countries']]
            if route=='/guides/self-tape-editing-and-compression.html':
                f=OFFERS['filmora'];table[prefix(locale)+route].extend(dict(href=f['href'],advertiser='filmora',placement='article-banner',market=country) for country in f['countries'])
    for locale in LANGS:
        p=filename(site,locale,'/privacy/')
        raw=p.read_text(encoding='utf-8');c=Content(raw)
        p.write_text(raw[:c.end]+'<p data-cj-privacy="true">'+esc(PRIVACY[locale])+'</p>'+raw[c.end:],encoding='utf-8')
    p=site/'assets/analytics.js';raw=p.read_text(encoding='utf-8')
    raw,n=re.subn(r'(const approved = )\{.*?\}(;\n    const entry = )',lambda m:m[1]+json.dumps(table,separators=(',',':'))+m[2],raw,count=1,flags=re.S);assert n==1
    p.write_text(raw,encoding='utf-8')
    print('Market-eligible banner placements:',len(table),'routes, approved partners; no homepage or country picker')
