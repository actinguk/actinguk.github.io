"""Render the reviewed voice representation directory after locale generation."""
import datetime as dt
import html
import re
import ipaddress
from urllib.parse import urlsplit

REGIONS=('uk','north-america','europe','asia-pacific','other')
STATUSES=('open','conditional','closed','unknown')
AGENCY_LOCATIONS = {'Amsterdam': ('Amsterdam', 'Amsterdam', 'Ámsterdam', 'Amsterdam', 'Амстердам', 'アムステルダム', '암스테르담', '阿姆斯特丹'), 'Auckland': ('Auckland', 'Auckland', 'Auckland', 'Auckland', 'Окленд', 'オークランド', '오클랜드', '奥克兰'), 'Berlin': ('Berlin', 'Berlin', 'Berlín', 'Berlino', 'Берлін', 'ベルリン', '베를린', '柏林'), 'Birmingham, England': ('Birmingham, England', 'Birmingham, Angleterre', 'Birmingham, Inglaterra', 'Birmingham, Inghilterra', 'Бірмінгем, Англія', 'バーミンガム、イングランド', '버밍엄, 잉글랜드', '伯明翰，英格兰'), 'Bristol, England': ('Bristol, England', 'Bristol, Angleterre', 'Bristol, Inglaterra', 'Bristol, Inghilterra', 'Бристоль, Англія', 'ブリストル、イングランド', '브리스톨, 잉글랜드', '布里斯托尔，英格兰'), 'Dallas–Fort Worth, Texas': ('Dallas–Fort Worth, Texas', 'Dallas–Fort Worth, Texas', 'Dallas–Fort Worth, Texas', 'Dallas–Fort Worth, Texas', 'Даллас — Форт-Верт, Техас', 'ダラス・フォートワース、テキサス州', '댈러스·포트워스, 텍사스', '达拉斯—沃思堡，得克萨斯州'), 'Datteln': ('Datteln', 'Datteln', 'Datteln', 'Datteln', 'Даттельн', 'ダッテルン', '다텔른', '达特尔恩'), 'Denver, Colorado': ('Denver, Colorado', 'Denver, Colorado', 'Denver, Colorado', 'Denver, Colorado', 'Денвер, Колорадо', 'デンバー、コロラド州', '덴버, 콜로라도', '丹佛，科罗拉多州'), 'Dublin': ('Dublin', 'Dublin', 'Dublín', 'Dublino', 'Дублін', 'ダブリン', '더블린', '都柏林'), 'Glasgow, Scotland': ('Glasgow, Schottland', 'Glasgow, Écosse', 'Glasgow, Escocia', 'Glasgow, Scozia', 'Глазго, Шотландія', 'グラスゴー、スコットランド', '글래스고, 스코틀랜드', '格拉斯哥，苏格兰'), 'Houston, Texas': ('Houston, Texas', 'Houston, Texas', 'Houston, Texas', 'Houston, Texas', "Г'юстон, Техас", 'ヒューストン、テキサス州', '휴스턴, 텍사스', '休斯敦，得克萨斯州'), 'London': ('London', 'Londres', 'Londres', 'Londra', 'Лондон', 'ロンドン', '런던', '伦敦'), 'London, England': ('London, England', 'Londres, Angleterre', 'Londres, Inglaterra', 'Londra, Inghilterra', 'Лондон, Англія', 'ロンドン、イングランド', '런던, 잉글랜드', '伦敦，英格兰'), 'Los Angeles': ('Los Angeles', 'Los Angeles', 'Los Ángeles', 'Los Angeles', 'Лос-Анджелес', 'ロサンゼルス', '로스앤젤레스', '洛杉矶'), 'Los Angeles · New York': ('Los Angeles · New York', 'Los Angeles · New York', 'Los Ángeles · Nueva York', 'Los Angeles · New York', 'Лос-Анджелес · Нью-Йорк', 'ロサンゼルス・ニューヨーク', '로스앤젤레스 · 뉴욕', '洛杉矶 · 纽约'), 'Los Angeles, California': ('Los Angeles, Kalifornien', 'Los Angeles, Californie', 'Los Ángeles, California', 'Los Angeles, California', 'Лос-Анджелес, Каліфорнія', 'ロサンゼルス、カリフォルニア州', '로스앤젤레스, 캘리포니아', '洛杉矶，加利福尼亚州'), 'Santa Monica, California': ('Santa Monica, Kalifornien', 'Santa Monica, Californie', 'Santa Mónica, California', 'Santa Monica, California', 'Санта-Моніка, Каліфорнія', 'サンタモニカ、カリフォルニア州', '샌타모니카, 캘리포니아', '圣莫尼卡，加利福尼亚州'), 'Sydney and Melbourne': ('Sydney und Melbourne', 'Sydney et Melbourne', 'Sídney y Melbourne', 'Sydney e Melbourne', 'Сідней і Мельбурн', 'シドニー・メルボルン', '시드니 및 멜버른', '悉尼和墨尔本'), 'Sydney · Melbourne · Brisbane': ('Sydney · Melbourne · Brisbane', 'Sydney · Melbourne · Brisbane', 'Sídney · Melbourne · Brisbane', 'Sydney · Melbourne · Brisbane', 'Сідней · Мельбурн · Брисбен', 'シドニー・メルボルン・ブリスベン', '시드니 · 멜버른 · 브리즈번', '悉尼 · 墨尔本 · 布里斯班'), 'Tokyo and Osaka': ('Tokio und Osaka', 'Tokyo et Osaka', 'Tokio y Osaka', 'Tokyo e Osaka', 'Токіо й Осака', '東京・大阪', '도쿄 및 오사카', '东京和大阪'), 'Toronto · Montreal · New York': ('Toronto · Montréal · New York', 'Toronto · Montréal · New York', 'Toronto · Montreal · Nueva York', 'Toronto · Montréal · New York', 'Торонто · Монреаль · Нью-Йорк', 'トロント・モントリオール・ニューヨーク', '토론토 · 몬트리올 · 뉴욕', '多伦多 · 蒙特利尔 · 纽约'), 'UK · London': ('London', 'Londres', 'Londres', 'Londra', 'Лондон', 'ロンドン', '런던', '伦敦'), 'Vancouver': ('Vancouver', 'Vancouver', 'Vancouver', 'Vancouver', 'Ванкувер', 'バンクーバー', '밴쿠버', '温哥华'), 'Vancouver · Toronto': ('Vancouver · Toronto', 'Vancouver · Toronto', 'Vancouver · Toronto', 'Vancouver · Toronto', 'Ванкувер · Торонто', 'バンクーバー・トロント', '밴쿠버 · 토론토', '温哥华 · 多伦多'), 'Vancouver · Toronto · Calgary': ('Vancouver · Toronto · Calgary', 'Vancouver · Toronto · Calgary', 'Vancouver · Toronto · Calgary', 'Vancouver · Toronto · Calgary', 'Ванкувер · Торонто · Калгарі', 'バンクーバー・トロント・カルガリー', '밴쿠버 · 토론토 · 캘거리', '温哥华 · 多伦多 · 卡尔加里')}

def localized_location(value,locale):
    locales=("de","fr","es","it","uk","ja","ko","zh-cn")
    return AGENCY_LOCATIONS[value][locales.index(locale)] if locale in locales and value in AGENCY_LOCATIONS else value

SPECIALISMS=('commercial','animation','games','audiobooks','dubbing','narration','corporate','general','multilingual','audio-drama')
# Fixed labels: controls, region names, submission states, then voice specialisms.
LABELS={
'en':['All','Region','Country','Submissions','Agencies shown','No agencies match these filters.','This directory covers talent representation, not casting marketplaces. We check public agency pages; inclusion is not an endorsement. Confirm current terms, eligibility and availability before contacting an agent.','Official website','Official submission instructions','Official policy / information','Source checked','Specialisms','United Kingdom','North America','Europe','Asia-Pacific','Other regions','Open to submissions','Conditional submissions','Closed to submissions','Submission status not stated','Commercial','Animation','Games','Audiobooks','Dubbing','Narration','Corporate','General voice work','Multilingual','Audio drama'],
'de':['Alle','Region','Land','Bewerbungen','Angezeigte Agenturen','Keine Agentur entspricht den Filtern.','Dieses Verzeichnis umfasst Künstlervertretungen, keine Casting-Plattformen. Wir prüfen öffentliche Agenturseiten; die Aufnahme ist keine Empfehlung. Prüfen Sie Bedingungen, Auswahlkriterien und Verfügbarkeit vor der Kontaktaufnahme.','Offizielle Website','Offizielle Bewerbungshinweise','Offizielle Richtlinien / Informationen','Quelle geprüft','Schwerpunkte','Vereinigtes Königreich','Nordamerika','Europa','Asien-Pazifik','Andere Regionen','Bewerbungen möglich','Bewerbungen unter Bedingungen','Keine Bewerbungen','Bewerbungsstatus nicht angegeben','Werbung','Animation','Spiele','Hörbücher','Synchronisation','Erzählung','Unternehmenskommunikation','Allgemeine Sprecherarbeit','Mehrsprachig','Hörspiel'],
'fr':['Toutes','Région','Pays','Candidatures','Agences affichées','Aucune agence ne correspond à ces filtres.','Cet annuaire concerne les agents artistiques, pas les plateformes de casting. Nous vérifions les pages publiques des agences ; leur présence ne vaut pas recommandation. Vérifiez les conditions, critères et disponibilités avant de contacter un agent.','Site officiel','Modalités officielles de candidature','Politique / informations officielles','Source vérifiée','Spécialités','Royaume-Uni','Amérique du Nord','Europe','Asie-Pacifique','Autres régions','Candidatures ouvertes','Candidatures sous conditions','Candidatures fermées','Statut des candidatures non précisé','Publicité','Animation','Jeux vidéo','Livres audio','Doublage','Narration','Communication d’entreprise','Voix généraliste','Multilingue','Fiction audio'],
'es':['Todas','Región','País','Solicitudes','Agencias mostradas','Ninguna agencia coincide con estos filtros.','Este directorio reúne agencias de representación artística, no mercados de casting. Consultamos páginas públicas; la inclusión no implica recomendación. Confirma las condiciones, los requisitos y la disponibilidad antes de contactar.','Sitio oficial','Instrucciones oficiales de solicitud','Política / información oficial','Fuente comprobada','Especialidades','Reino Unido','Norteamérica','Europa','Asia-Pacífico','Otras regiones','Solicitudes abiertas','Solicitudes sujetas a condiciones','Solicitudes cerradas','Estado de solicitudes no indicado','Publicidad','Animación','Videojuegos','Audiolibros','Doblaje','Narración','Comunicación corporativa','Locución general','Multilingüe','Ficción sonora'],
'it':['Tutte','Regione','Paese','Candidature','Agenzie mostrate','Nessuna agenzia corrisponde ai filtri.','Questo elenco riguarda le agenzie di rappresentanza artistica, non le piattaforme di casting. Controlliamo i siti pubblici delle agenzie; la presenza non è una raccomandazione. Verificate condizioni, requisiti e disponibilità prima di contattarle.','Sito ufficiale','Istruzioni ufficiali di candidatura','Politica / informazioni ufficiali','Fonte controllata','Specializzazioni','Regno Unito','Nord America','Europa','Asia-Pacifico','Altre regioni','Candidature aperte','Candidature soggette a condizioni','Candidature chiuse','Stato candidature non indicato','Pubblicità','Animazione','Videogiochi','Audiolibri','Doppiaggio','Narrazione','Comunicazione aziendale','Lavoro vocale generale','Multilingue','Dramma audio'],
'uk':['Усі','Регіон','Країна','Заявки','Показано агенцій','Жодна агенція не відповідає цим фільтрам.','Цей каталог охоплює агенції з представництва талантів, а не кастингові платформи. Ми перевіряємо публічні сторінки агенцій; наявність у каталозі не є рекомендацією. Перед зверненням уточніть умови, вимоги та доступність.','Офіційний сайт','Офіційні інструкції щодо заявки','Офіційна політика / інформація','Джерело перевірено','Спеціалізації','Велика Британія','Північна Америка','Європа','Азійсько-Тихоокеанський регіон','Інші регіони','Заявки приймаються','Заявки за певних умов','Заявки не приймаються','Статус прийому заявок не вказано','Реклама','Анімація','Відеоігри','Аудіокниги','Дубляж','Нарація','Корпоративна комунікація','Загальна голосова робота','Багатомовність','Аудіодрама'],
'ja':['すべて','地域','国','応募受付','表示中の事務所','この条件に該当する事務所はありません。','この一覧はタレントの代理・マネジメント事務所を対象とし、キャスティングの仲介市場は含みません。公開ページを確認していますが、掲載は推薦ではありません。連絡前に条件、資格、受付状況を確認してください。','公式サイト','公式応募案内','公式方針・情報','情報源確認日','専門分野','英国','北米','ヨーロッパ','アジア太平洋','その他の地域','応募受付中','条件付きで受付','応募受付停止','応募状況の記載なし','広告','アニメーション','ゲーム','オーディオブック','吹き替え','ナレーション','企業向け','一般的な声の仕事','多言語','オーディオドラマ'],
'ko':['전체','지역','국가','지원 접수','표시된 에이전시','이 필터에 맞는 에이전시가 없습니다.','이 목록은 캐스팅 중개 플랫폼이 아닌 배우 대리·매니지먼트 에이전시를 다룹니다. 공개 페이지를 확인했지만 등재가 추천을 뜻하지는 않습니다. 연락 전에 조건, 자격 및 접수 여부를 확인하세요.','공식 웹사이트','공식 지원 안내','공식 정책 / 정보','출처 확인일','전문 분야','영국','북미','유럽','아시아 태평양','기타 지역','지원 접수 중','조건부 접수','지원 접수 종료','지원 상태 미기재','광고','애니메이션','게임','오디오북','더빙','내레이션','기업용','일반 음성 연기','다국어','오디오 드라마'],
'zh-cn':['全部','地区','国家或地区','申请状态','显示的经纪机构','没有符合筛选条件的机构。','本目录收录艺人经纪机构，而非选角交易平台。我们核对机构的公开页面，但收录不代表推荐。联系前请确认条款、资格及当前申请状态。','官方网站','官方申请指南','官方政策／信息','来源核对日期','专长','英国','北美','欧洲','亚太地区','其他地区','开放申请','有条件接受申请','暂不接受申请','未说明申请状态','广告','动画','游戏','有声书','译制配音','旁白','企业配音','一般声音工作','多语言','广播剧'],
}
# Localised country names for expected agency territories. Extend when adding countries.
COUNTRIES={
'GB':['United Kingdom','Vereinigtes Königreich','Royaume-Uni','Reino Unido','Regno Unito','Велика Британія','英国','영국','英国'],
'US':['United States','USA','États-Unis','Estados Unidos','Stati Uniti','США','米国','미국','美国'],
'CA':['Canada','Kanada','Canada','Canadá','Canada','Канада','カナダ','캐나다','加拿大'],
'AU':['Australia','Australien','Australie','Australia','Australia','Австралія','オーストラリア','호주','澳大利亚'],
'NZ':['New Zealand','Neuseeland','Nouvelle-Zélande','Nueva Zelanda','Nuova Zelanda','Нова Зеландія','ニュージーランド','뉴질랜드','新西兰'],
'IE':['Ireland','Irland','Irlande','Irlanda','Irlanda','Ірландія','アイルランド','아일랜드','爱尔兰'],
'DE':['Germany','Deutschland','Allemagne','Alemania','Germania','Німеччина','ドイツ','독일','德国'],
'FR':['France','Frankreich','France','Francia','Francia','Франція','フランス','프랑스','法国'],
'ES':['Spain','Spanien','Espagne','España','Spagna','Іспанія','スペイン','스페인','西班牙'],
'IT':['Italy','Italien','Italie','Italia','Italia','Італія','イタリア','이탈리아','意大利'],
'NL':['Netherlands','Niederlande','Pays-Bas','Países Bajos','Paesi Bassi','Нідерланди','オランダ','네덜란드','荷兰'],
'BE':['Belgium','Belgien','Belgique','Bélgica','Belgio','Бельгія','ベルギー','벨기에','比利时'],
'CH':['Switzerland','Schweiz','Suisse','Suiza','Svizzera','Швейцарія','スイス','스위스','瑞士'],
'AT':['Austria','Österreich','Autriche','Austria','Austria','Австрія','オーストリア','오스트리아','奥地利'],
'SE':['Sweden','Schweden','Suède','Suecia','Svezia','Швеція','スウェーデン','스웨덴','瑞典'],
'DK':['Denmark','Dänemark','Danemark','Dinamarca','Danimarca','Данія','デンマーク','덴마크','丹麦'],
'NO':['Norway','Norwegen','Norvège','Noruega','Norvegia','Норвегія','ノルウェー','노르웨이','挪威'],
'FI':['Finland','Finnland','Finlande','Finlandia','Finlandia','Фінляндія','フィンランド','핀란드','芬兰'],
'PL':['Poland','Polen','Pologne','Polonia','Polonia','Польща','ポーランド','폴란드','波兰'],
'PT':['Portugal','Portugal','Portugal','Portugal','Portogallo','Португалія','ポルトガル','포르투갈','葡萄牙'],
'JP':['Japan','Japan','Japon','Japón','Giappone','Японія','日本','일본','日本'],
'KR':['South Korea','Südkorea','Corée du Sud','Corea del Sur','Corea del Sud','Південна Корея','韓国','대한민국','韩国'],
'CN':['China','China','Chine','China','Cina','Китай','中国','중국','中国'],
'HK':['Hong Kong','Hongkong','Hong Kong','Hong Kong','Hong Kong','Гонконг','香港','홍콩','香港'],
'SG':['Singapore','Singapur','Singapour','Singapur','Singapore','Сінгапур','シンガポール','싱가포르','新加坡'],
'IN':['India','Indien','Inde','India','India','Індія','インド','인도','印度'],
'ZA':['South Africa','Südafrika','Afrique du Sud','Sudáfrica','Sudafrica','Південна Африка','南アフリカ','남아프리카 공화국','南非'],
'BR':['Brazil','Brasilien','Brésil','Brasil','Brasile','Бразилія','ブラジル','브라질','巴西'],
'MX':['Mexico','Mexiko','Mexique','México','Messico','Мексика','メキシコ','멕시코','墨西哥'],
}
SLOT=re.compile(r'(<section\b[^>]*\bid="agencies"[^>]*>\s*.*?<h2\b[^>]*>.*?</h2>\s*)<p\b[^>]*>.*?</p>',re.S)
EMAIL=re.compile(r'[\w.+-]+@[\w.-]+\.[a-z]{2,}',re.I)
def esc(x):return html.escape(str(x),quote=True)
def date(x):
    if not isinstance(x,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',x):raise ValueError('Invalid agency check date')
    return dt.date.fromisoformat(x)
def url(x):
    if not isinstance(x,str) or re.search(r'\s|[<>]',x):raise ValueError('Invalid agency URL')
    u=urlsplit(x)
    if u.scheme!='https' or not u.hostname or not '.' in u.hostname or u.port or u.username or u.password:raise ValueError('Agency URL must be HTTPS with a public host')
    try:ipaddress.ip_address(u.hostname)
    except ValueError:pass
    else:raise ValueError('Agency URL cannot be IP')
    if EMAIL.search(x):raise ValueError('Do not publish email addresses')
    return u.hostname.casefold().removeprefix('www.')
def validate(data):
    checked=date(data['checked'])
    if checked>dt.datetime.now(dt.timezone.utc).date():raise ValueError('Agency directory check date is in future')
    if not isinstance(data['records'],list) or not data['records']:raise ValueError('Agency directory is empty')
    ids=set(); identities=set(); websites=set()
    for x in data['records']:
        key=x['id']; name=x['name']
        if not isinstance(key,str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',key) or key in ids:raise ValueError('Duplicate or invalid agency id')
        if not isinstance(name,str) or not name.strip() or len(name)>180:raise ValueError('Invalid agency name')
        identity=' '.join(name.casefold().split()); h=url(x['website']); website=urlsplit(x['website'])
        webid=(h,website.path.rstrip('/').casefold(),website.query)
        if identity in identities or webid in websites:raise ValueError('Duplicate agency name or website')
        ids.add(key);identities.add(identity);websites.add(webid)
        if x['region'] not in REGIONS or x['status'] not in STATUSES or x['country'] not in COUNTRIES:raise ValueError('Invalid agency region, status or country: '+key)
        if (x['country']=='GB')!=(x['region']=='uk'):raise ValueError('UK agency country and region mismatch: '+key)
        if not isinstance(x['location'],str) or not x['location'].strip() or len(x['location'])>120:raise ValueError('Invalid agency location: '+key)
        app=x['applicationUrl']
        if app is not None:url(app)
        if x['status'] in ('open','conditional') and not app:raise ValueError('Application URL required for open or conditional agency: '+key)
        if date(x['verifiedOn'])>checked:raise ValueError('Source check exceeds directory check date: '+key)
        specs=x['specialisms']
        if not isinstance(specs,list) or any(y not in SPECIALISMS for y in specs) or len(set(specs))!=len(specs):raise ValueError('Invalid agency specialism: '+key)
        s=x['summary']
        if not isinstance(s,dict) or set(s)!=set(LABELS):raise ValueError('All nine agency summaries required: '+key)
        for v in [name,x['location'],*s.values()]:
            if not isinstance(v,str) or not v.strip() or len(v)>1400 or EMAIL.search(v):raise ValueError('Invalid agency public text: '+key)
def country_label(code,locale):return COUNTRIES[code][list(LABELS).index(locale)]
def select(field,label,options,alltext):
    if len(options)<2:return ''
    opts=f'<option value="all">{esc(alltext)}</option>'+''.join(f'<option value="{esc(k)}">{esc(v)}</option>' for k,v in options)
    return f'<label><span id="voice-agency-filter-label-{field}">{esc(label)}</span><select aria-labelledby="voice-agency-filter-label-{field}" aria-controls="voice-agency-grid" data-agency-filter="{field}">{opts}</select></label>'
def render(data,locale,date_label):
    labels=LABELS[locale]
    records=sorted(data['records'],key=lambda x:(REGIONS.index(x['region']),STATUSES.index(x['status']),x['country'],x['name'].casefold()))
    regions=[(r,labels[12+i]) for i,r in enumerate(REGIONS) if any(x['region']==r for x in records)]
    countries=[(c,country_label(c,locale)) for c in sorted({x['country'] for x in records},key=lambda c:(c!='GB',country_label(c,locale)))]
    statuses=[(s,labels[17+i]) for i,s in enumerate(STATUSES) if any(x['status']==s for x in records)]
    specialisms=[(s,labels[21+i]) for i,s in enumerate(SPECIALISMS) if any(s in x['specialisms'] for x in records)]
    controls='<div data-agency-filters hidden>'+select('region',labels[1],regions,labels[0])+select('country',labels[2],countries,labels[0])+select('status',labels[3],statuses,labels[0])+select('specialisms',labels[11],specialisms,labels[0])+'</div>'
    cards=[]
    for x in records:
        attrs=' '.join(f'data-agency-{f}="{esc(x[f])}"' for f in ('region','country','status'))+f' data-agency-specialisms="{esc(" ".join(x["specialisms"]))}"'
        status=labels[17+STATUSES.index(x['status'])]
        links=f'<a aria-label="{esc(labels[7])} — {esc(x["name"])}" href="{esc(x["website"])}" target="_blank" rel="noopener noreferrer">{esc(labels[7])}</a>'
        if x['applicationUrl']:
            linklabel=labels[8 if x['status'] in ('open','conditional') else 9]
            links+=f'<a aria-label="{esc(linklabel)} — {esc(x["name"])}" href="{esc(x["applicationUrl"])}" target="_blank" rel="noopener noreferrer">{esc(linklabel)}</a>'
        specs=', '.join(labels[21+SPECIALISMS.index(y)] for y in x['specialisms'])
        specrow=f'<li>{esc(labels[11])}: {esc(specs)}</li>' if specs else ''
        place=country_label(x["country"],locale)
        if x["location"] not in ("UK","United Kingdom",COUNTRIES[x["country"]][0]):place=localized_location(x["location"],locale)+" · "+place
        cards.append(f'<article id="agency-{esc(x["id"])}" class="voice-agency-card" {attrs}><h3 id="agency-title-{esc(x["id"])}">{esc(x["name"])}</h3><p class="voice-agency-location">{esc(place)}</p><p class="voice-agency-badge">{esc(status)}</p><p>{esc(x["summary"][locale])}</p><ul class="voice-agency-meta">{specrow}<li>{esc(labels[10])}: <time datetime="{esc(x["verifiedOn"])}">{esc(date_label(x["verifiedOn"],locale))}</time></li></ul><div class="voice-agency-links">{links}</div></article>')
    return f'<div data-agency-rendered="true"><p>{esc(labels[6])}</p><p id="voice-agency-count" role="status" aria-live="polite" aria-atomic="true">{esc(labels[4])}: <span data-agency-count>{len(cards)}</span></p>{controls}<p id="voice-agency-empty" hidden>{esc(labels[5])}</p><div id="voice-agency-grid">{"".join(cards)}</div></div>'
def transform(page,data,locale,date_label):
    if 'data-agency-rendered="true"' in page:raise ValueError('Agency overlay applied twice')
    output,n=SLOT.subn(lambda m:m[1]+render(data,locale,date_label),page,count=1)
    if n!=1:
        if locale!='en' and re.search(r'<meta\b[^>]*name="robots"[^>]*content="[^"]*noindex',page,re.I):return None
        raise ValueError('Agency placeholder missing in '+locale)
    if output.count('</body>')!=1:raise ValueError('Expected one body end')
    return output.replace('</body>','<script src="/assets/voice-agencies.js" defer></script>\n</body>',1)
def render_site(site,data,date_label):
    validate(data)
    for locale in LABELS:
        path=site/('' if locale=='en' else locale)/'voice-acting-jobs/index.html'
        if not path.is_file():
            if locale=='en':raise ValueError('Voice agency desk missing in export')
            continue
        output=transform(path.read_text(encoding='utf-8'),data,locale,date_label)
        if output is not None:path.write_text(output,encoding='utf-8')
