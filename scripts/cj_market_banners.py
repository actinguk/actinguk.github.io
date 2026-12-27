"""Reviewed original CJ creatives, automatically limited to eligible countries."""
import json,re
from html import escape
from voice_sitemap import LANGS,filename,Page,BASE,prefix
OFFERS={
 'pressrelease':dict(href='https://www.tkqlhce.com/click-101970860-10754734',image='pressrelease-10754734.jpg',width=200,height=200,countries=['GB','US','CA'],alt='24-7PressRelease.com — press release distribution'),
 'jalbum':dict(href='https://www.kqzyfj.com/click-101970860-11039199',image='jalbum-11039199.jpg',width=300,height=250,countries=['GB','DE','FR','ES','IT','JP','KR','CN','UA','US','CA'],alt='jAlbum — professional web photo albums'),
 'corel':dict(href='https://www.dpbolvw.net/click-101970860-10726054',image='corel-10726054.jpg',width=300,height=250,countries=['US','CA'],alt='Corel — creative software'),
}
ROUTES={
 '/share-your-news/':('pressrelease','form'),
 '/agents/':('jalbum','directory'),
 '/guides/headshots-cvs-and-showreels.html':('jalbum','article'),
 '/guides/self-tape-editing-and-compression.html':('corel','article'),
 '/casting-opportunities/':('corel','jobs'),
}
DISCLOSURE={
 '':'We may earn a commission on eligible purchases through this link.',
 'de':'Für berechtigte Käufe über diesen Link können wir eine Provision erhalten.',
 'fr':'Nous pouvons percevoir une commission sur les achats éligibles via ce lien.',
 'es':'Podemos recibir una comisión por las compras que cumplan los requisitos a través de este enlace.',
 'it':'Potremmo ricevere una commissione sugli acquisti idonei effettuati tramite questo link.',
 'uk':'Ми можемо отримати комісію за покупки, що відповідають умовам, за цим посиланням.',
 'ja':'このリンク経由で対象商品が購入された場合、当サイトは紹介料を受け取ることがあります。',
 'ko':'이 링크를 통한 적격 구매에 대해 수수료를 받을 수 있습니다.',
 'zh-cn':'通过此链接购买符合条件的商品时，我们可能获得佣金。',
}
PORTFOLIO={
 '':'If you need to share a collection of photographs, jAlbum is one option for making web photo galleries.',
 'de':'Wenn Sie eine Fotosammlung teilen möchten, ist jAlbum eine Möglichkeit, Online-Fotogalerien zu erstellen.',
 'fr':'Si vous devez partager une sélection de photos, jAlbum est une option pour créer des galeries en ligne.',
 'es':'Si necesitas compartir una selección de fotografías, jAlbum es una opción para crear galerías web.',
 'it':'Se devi condividere una raccolta di fotografie, jAlbum è una delle opzioni per creare gallerie online.',
 'uk':'Якщо потрібно поділитися добіркою фотографій, jAlbum — один із варіантів створення онлайн-галерей.',
 'ja':'写真をまとめて共有する必要がある場合、jAlbumはウェブ写真ギャラリーを作る選択肢の一つです。',
 'ko':'사진 모음을 공유해야 한다면 jAlbum은 웹 사진 갤러리를 만드는 방법 중 하나입니다.',
 'zh-cn':'如果需要分享一组照片，jAlbum 是创建网络相册的选择之一。',
}
VIDEO={
 '':'For a self-tape that needs trimming, Corel offers creative and video-editing software. No paid editor is necessary to apply for a role.',
 'de':'Für den Schnitt eines Self-Tapes bietet Corel Kreativ- und Videobearbeitungssoftware an. Für eine Bewerbung ist kein kostenpflichtiges Schnittprogramm erforderlich.',
 'fr':'Pour couper un self-tape, Corel propose des logiciels de création et de montage vidéo. Aucun logiciel payant n’est nécessaire pour postuler.',
 'es':'Para recortar una audición grabada, Corel ofrece herramientas creativas y de edición de vídeo. No necesitas un editor de pago para optar a un papel.',
 'it':'Per tagliare un self-tape, Corel offre software creativo e di montaggio video. Non serve un programma a pagamento per candidarsi a un ruolo.',
 'uk':'Якщо потрібно обрізати самопробу, Corel пропонує програми для творчості й монтажу відео. Платний редактор не потрібен для подання заявки на роль.',
 'ja':'セルフテープを短く編集する場合、Corelはクリエイティブ・動画編集ソフトを提供しています。応募に有料編集ソフトは必要ありません。',
 'ko':'셀프테이프를 편집해야 한다면 Corel은 영상 편집 및 창작 소프트웨어를 제공합니다. 배역에 지원하는 데 유료 편집기는 필요하지 않습니다.',
 'zh-cn':'如果需要裁剪自录试镜视频，Corel 提供创意和视频编辑软件。申请角色不需要付费编辑器。',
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
    context=PORTFOLIO[locale] if name=='jalbum' else VIDEO[locale] if name=='corel' else 'Submitting news to Acting UK is free. Independent press-release distribution is an optional paid service.'
    placement='article-banner' if mode=='article' else 'directory-banner'
    return f'<div class="cj-market-banner" data-cj-market-banner="{name}" data-cj-mode="{mode}" data-cj-countries="{",".join(o["countries"])}" data-cj-placement="{placement}" hidden><template><p class="cj-context">{esc(context)}</p><p class="cj-disclosure">{esc(DISCLOSURE[locale])}</p><a class="affiliate-banner-link" data-cj-href="{o["href"]}" target="_blank" rel="sponsored noopener noreferrer" referrerpolicy="no-referrer"><img src="/assets/affiliate/{o["image"]}" alt="{esc(o["alt"])}" width="{o["width"]}" height="{o["height"]}" loading="eager" decoding="async"></a></template></div>'
def insert(raw,locale,route,Content):
    name,mode=ROUTES[route]
    block=banner(locale,name,mode)
    if mode=='form':
        m=re.search(r'<p id="status"[^>]*>.*?</p>',raw,re.S);assert m,route
        offset=m.end()
    elif mode=='jobs':
        ends=list(re.finditer(r'</section>',raw));assert len(ends)>=2,route
        offset=ends[1].end()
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
    for locale in LANGS:
        p=filename(site,locale,'/privacy/')
        raw=p.read_text(encoding='utf-8');c=Content(raw)
        p.write_text(raw[:c.end]+'<p data-cj-privacy="true">'+esc(PRIVACY[locale])+'</p>'+raw[c.end:],encoding='utf-8')
    p=site/'assets/analytics.js';raw=p.read_text(encoding='utf-8')
    raw,n=re.subn(r'(const approved = )\{.*?\}(;\n    const entry = )',lambda m:m[1]+json.dumps(table,separators=(',',':'))+m[2],raw,count=1,flags=re.S);assert n==1
    raw,n=re.subn(r'    if \(entry && entry\.advertiser === "jalbum"[^\n]+\n','    if (entry && (!link.closest("[data-cj-market-banner]") || link.closest("[data-cj-market-banner]").hidden || link.closest("[data-cj-market-banner]").dataset.cjMarket !== entry.market)) return;\n',raw,count=1);assert n==1
    p.write_text(raw,encoding='utf-8')
    print('Market-eligible banner placements:',len(table),'routes, 3 approved partners; no homepage or country picker')
