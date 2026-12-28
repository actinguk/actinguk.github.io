"""Reviewed original CJ creatives, automatically limited to eligible countries."""
import json,re
from html import escape
from voice_sitemap import LANGS,filename,Page,BASE,prefix
OFFERS={
 'wondershare':dict(href='https://www.anrdoezrs.net/click-101970860-17234742',image='wondershare-pdf-privacy-17234742.png',width=300,height=250,countries=['GB'],alt='Wondershare PDFelement – protect your PDFs, protect your privacy'),
 'ugreen':dict(href='https://www.tkqlhce.com/click-101970860-17304223?url=https%3A%2F%2Fuk.ugreen.com%2Fproducts%2Fnexode-pro-power-bank-10000mah-45w-built-in-cable%3Fvariant%3D50935670604082%26country%3DGB&cjsku=shopify_GB_10118544425266_50935670604082',image='ugreen-nexode-pro-10000mah.png',width=433,height=577,countries=['GB'],alt='Ugreen Nexode Pro 10,000mAh power bank with built-in cable'),
 'pressrelease':dict(href='https://www.tkqlhce.com/click-101970860-10754734',image='pressrelease-10754734.jpg',width=200,height=200,countries=['GB','US','CA'],alt='24-7PressRelease.com — press release distribution'),
 'corel':dict(href='https://www.dpbolvw.net/click-101970860-10726054',image='corel-10726054.jpg',width=300,height=250,countries=['US','CA'],alt='Corel — creative software'),
}
ROUTES={
 '/guides/headshots-cvs-and-showreels.html':('wondershare','article'),
 '/guides/self-tapes-that-work.html':('ugreen','article'),
 '/share-your-news/':('pressrelease','form'),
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
PDF_PRIVACY={
 '':'Keep private documents separate from your casting materials. Wondershare PDFelement offers optional PDF password protection for private documents. Do not password-protect an audition CV that casting needs to open, or upload personal documents to AI tools. No purchase is required.',
 'de':'Bewahre private Dokumente getrennt von deinen Casting-Unterlagen auf. Wondershare PDFelement bietet optionalen PDF-Passwortschutz für private Dokumente. Schütze einen Casting-Lebenslauf, den das Casting-Team öffnen muss, nicht mit einem Passwort und lade keine persönlichen Dokumente in KI-Tools hoch. Ein Kauf ist nicht erforderlich.',
 'fr':'Séparez vos documents personnels de vos supports de casting. Wondershare PDFelement propose une protection facultative des PDF privés par mot de passe. Ne protégez pas par mot de passe un CV que l’équipe de casting doit pouvoir ouvrir et ne téléversez pas de documents personnels dans des outils d’IA. Aucun achat n’est nécessaire.',
 'es':'Mantén los documentos privados separados de tus materiales de casting. Wondershare PDFelement ofrece protección opcional de PDF privados con contraseña. No pongas contraseña a un currículo que el equipo de casting necesita abrir ni subas documentos personales a herramientas de IA. No es necesario comprar nada.',
 'it':'Tieni i documenti privati separati dai materiali per i casting. Wondershare PDFelement offre una protezione facoltativa dei PDF privati tramite password. Non proteggere con password un CV che il casting deve poter aprire e non caricare documenti personali negli strumenti di IA. Non occorre acquistare nulla.',
 'uk':'Зберігайте приватні документи окремо від матеріалів для кастингу. Wondershare PDFelement пропонує необов’язковий захист приватних PDF паролем. Не захищайте паролем резюме, яке кастинг-команді потрібно відкрити, і не завантажуйте особисті документи в інструменти ШІ. Купувати нічого не потрібно.',
 'ja':'個人的な書類はキャスティング用の資料と分けて管理しましょう。Wondershare PDFelementでは、必要に応じて個人的なPDFをパスワードで保護できます。審査担当者が開く必要のある応募用経歴書にはパスワードを設定せず、個人的な書類をAIツールにアップロードしないでください。購入は不要です。',
 'ko':'개인 문서는 캐스팅 자료와 별도로 보관하세요. Wondershare PDFelement는 개인 PDF 문서를 선택적으로 비밀번호로 보호할 수 있는 기능을 제공합니다. 캐스팅 담당자가 열어야 하는 오디션 이력서에는 비밀번호를 설정하지 말고, 개인 문서를 AI 도구에 업로드하지 마세요. 구매는 필수가 아닙니다.',
 'zh-cn':'把私人文件与选角材料分开保管。Wondershare PDFelement 提供可选的私人 PDF 密码保护功能。不要给选角团队需要打开的试镜简历设置密码，也不要将个人文件上传到 AI 工具。无需购买。',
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
POWER={
 '':'Charge your phone before filming. If you are recording away from a socket, Ugreen’s 10,000mAh power bank with a built-in cable is one compact backup. Buying one is optional.',
 'de':'Lade dein Smartphone vor der Aufnahme auf. Wenn keine Steckdose in der Nähe ist, kann die Ugreen-Powerbank mit 10.000 mAh und integriertem Kabel als kompakte Reserve dienen. Der Kauf ist freiwillig.',
 'fr':'Rechargez votre téléphone avant de filmer. Si vous filmez loin d’une prise, la batterie externe Ugreen de 10 000 mAh avec câble intégré constitue une solution de secours compacte. Son achat est facultatif.',
 'es':'Carga el móvil antes de grabar. Si grabas lejos de un enchufe, la batería externa Ugreen de 10.000 mAh con cable integrado es una opción compacta de respaldo. Su compra es opcional.',
 'it':'Carica il telefono prima di registrare. Se riprendi lontano da una presa, il power bank Ugreen da 10.000 mAh con cavo integrato è una riserva compatta. Acquistarlo è facoltativo.',
 'uk':'Зарядіть телефон перед зйомкою. Якщо знімаєте там, де немає розетки, компактним запасним джерелом живлення може бути павербанк Ugreen на 10 000 мА·год із вбудованим кабелем. Купувати його необов’язково.',
 'ja':'撮影前にスマートフォンを充電しておきましょう。コンセントのない場所で撮影する場合、ケーブル内蔵のUgreen 10,000mAhモバイルバッテリーはコンパクトな予備電源の一つです。購入は任意です。',
 'ko':'촬영 전에 휴대전화를 충전하세요. 콘센트가 없는 곳에서 촬영할 때 케이블이 내장된 Ugreen 10,000mAh 보조 배터리는 휴대하기 좋은 예비 전원입니다. 구매는 선택 사항입니다.',
 'zh-cn':'拍摄前给手机充足电。如果在远离插座的地方拍摄，内置线缆的 Ugreen 10,000mAh 移动电源是便携的备用选择之一。是否购买由您决定。',
}
POWER_ALT={
 '':'Ugreen Nexode Pro 10,000mAh power bank with built-in cable',
 'de':'Ugreen Nexode Pro Powerbank mit 10.000 mAh und integriertem Kabel',
 'fr':'Batterie externe Ugreen Nexode Pro de 10 000 mAh avec câble intégré',
 'es':'Batería externa Ugreen Nexode Pro de 10.000 mAh con cable integrado',
 'it':'Power bank Ugreen Nexode Pro da 10.000 mAh con cavo integrato',
 'uk':'Павербанк Ugreen Nexode Pro на 10 000 мА·год із вбудованим кабелем',
 'ja':'ケーブル内蔵のUgreen Nexode Pro 10,000mAhモバイルバッテリー',
 'ko':'케이블이 내장된 Ugreen Nexode Pro 10,000mAh 보조 배터리',
 'zh-cn':'内置线缆的 Ugreen Nexode Pro 10,000mAh 移动电源',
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
    context=PDF_PRIVACY[locale] if name=='wondershare' else POWER[locale] if name=='ugreen' else VIDEO[locale] if name=='corel' else 'Submitting news to Acting UK is free. Independent press-release distribution is an optional paid service.'
    alt=PDF_ALT[locale] if name=='wondershare' else POWER_ALT[locale] if name=='ugreen' else o['alt']
    placement='article-banner' if mode=='article' else 'directory-banner'
    return f'<div class="cj-market-banner" data-cj-market-banner="{name}" data-cj-mode="{mode}" data-cj-countries="{",".join(o["countries"])}" data-cj-placement="{placement}" hidden><template><p class="cj-context">{esc(context)}</p><p class="cj-disclosure">{esc(DISCLOSURE[locale])}</p><a class="affiliate-banner-link" data-cj-href="{esc(o["href"])}" target="_blank" rel="sponsored noopener noreferrer" referrerpolicy="no-referrer"><img src="/assets/affiliate/{o["image"]}" alt="{esc(alt)}" width="{o["width"]}" height="{o["height"]}" loading="eager" decoding="async"></a></template></div>'
def insert(raw,locale,route,Content):
    name,mode=ROUTES[route]
    block=banner(locale,name,mode)
    if mode=='form':
        m=re.search(r'<p id="status"[^>]*>.*?</p>',raw,re.S);assert m,route
        offset=m.end()
    elif mode=='jobs':
        ends=list(re.finditer(r'</section>',raw));assert len(ends)>=2,route
        offset=ends[1].end()
    elif name in ('ugreen','wondershare'):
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
    for locale in LANGS:
        p=filename(site,locale,'/privacy/')
        raw=p.read_text(encoding='utf-8');c=Content(raw)
        p.write_text(raw[:c.end]+'<p data-cj-privacy="true">'+esc(PRIVACY[locale])+'</p>'+raw[c.end:],encoding='utf-8')
    p=site/'assets/analytics.js';raw=p.read_text(encoding='utf-8')
    raw,n=re.subn(r'(const approved = )\{.*?\}(;\n    const entry = )',lambda m:m[1]+json.dumps(table,separators=(',',':'))+m[2],raw,count=1,flags=re.S);assert n==1
    p.write_text(raw,encoding='utf-8')
    print('Market-eligible banner placements:',len(table),'routes, approved partners; no homepage or country picker')
