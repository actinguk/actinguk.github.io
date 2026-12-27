"""Build the voice desk from the existing reviewed opportunity batch, after localisation."""
import datetime as dt
import html
import re
from urllib.parse import urlsplit

# Fixed editorial terminology; fields not stated in source stay explicitly unknown.
# Each row: all, mode, type, experience, count-label, empty, source notice,
# pay, application, deadline, rolling, source checked, original wording,
# modes 4; types 8; experience 4; AI label + states 4.
LABELS = {
'en': ['All','Recording location','Voice work','Experience','Open paid listings','No active listings match these filters.','Source listings checked by Acting UK; employers are not independently vetted. Confirm rates, terms and eligibility before applying.','Advertised pay','View original call and apply','Closing date','No closing date stated; check availability','Source checked','Source wording',
'Remote','Studio / in person','Hybrid','Not stated','Animation','Audio drama','Audiobook','Commercial','Dubbing','Game','Narration','Other voice performance','Open to all levels','Beginners welcome','Professional experience required','Not stated','AI / voice use','AI use explicitly prohibited','AI use subject to stated licence terms','AI use requested — review terms carefully','Not stated — confirm in contract'],
'de': ['Alle','Aufnahmeort','Art der Sprechrolle','Erfahrung','Offene bezahlte Angebote','Keine offenen Angebote entsprechen diesen Filtern.','Acting UK hat die Ausschreibungsquellen geprüft; Arbeitgeber wurden nicht unabhängig überprüft. Honorar, Bedingungen und Eignung vor der Bewerbung klären.','Angegebenes Honorar','Originalausschreibung ansehen und bewerben','Bewerbungsfrist','Keine Frist angegeben; Verfügbarkeit prüfen','Quelle geprüft','Originalwortlaut',
'Remote','Studio / vor Ort','Hybrid','Nicht angegeben','Animation','Hörspiel','Hörbuch','Werbung','Synchronisation','Spiel','Erzählung','Andere Sprecherrolle','Alle Erfahrungsstufen','Einsteiger willkommen','Berufserfahrung erforderlich','Nicht angegeben','KI / Stimmnutzung','KI-Nutzung ausdrücklich untersagt','KI-Nutzung gemäß angegebenen Lizenzbedingungen','KI-Nutzung verlangt – Bedingungen sorgfältig prüfen','Nicht angegeben – im Vertrag klären'],
'fr': ['Tout','Lieu d’enregistrement','Type de voix','Expérience','Offres rémunérées ouvertes','Aucune offre ouverte ne correspond à ces filtres.','Acting UK a vérifié les annonces à la source ; les employeurs ne sont pas contrôlés indépendamment. Confirmez les tarifs, conditions et critères avant de postuler.','Rémunération annoncée','Voir l’annonce originale et postuler','Date limite','Aucune date limite indiquée ; vérifier la disponibilité','Source vérifiée','Texte original',
'À distance','Studio / sur place','Hybride','Non précisé','Animation','Fiction audio','Livre audio','Publicité','Doublage','Jeu vidéo','Narration','Autre interprétation vocale','Tous niveaux','Débutants bienvenus','Expérience professionnelle requise','Non précisé','IA / utilisation de la voix','Utilisation de l’IA expressément interdite','Utilisation de l’IA soumise aux licences indiquées','Utilisation de l’IA demandée – examiner les conditions','Non précisé – confirmer dans le contrat'],
'es': ['Todas','Lugar de grabación','Tipo de voz','Experiencia','Ofertas remuneradas abiertas','No hay ofertas abiertas que coincidan con estos filtros.','Acting UK ha comprobado las fuentes; no ha verificado de forma independiente a los empleadores. Confirma las tarifas, condiciones y requisitos antes de solicitar.','Remuneración anunciada','Ver convocatoria original y solicitar','Fecha límite','Sin fecha límite indicada; comprobar disponibilidad','Fuente comprobada','Texto original',
'A distancia','Estudio / presencial','Híbrido','No indicado','Animación','Ficción sonora','Audiolibro','Publicidad','Doblaje','Videojuegos','Narración','Otra interpretación vocal','Todos los niveles','Principiantes bienvenidos','Experiencia profesional requerida','No indicado','IA / uso de la voz','Uso de IA expresamente prohibido','Uso de IA sujeto a las condiciones de licencia indicadas','Se solicita uso de IA: revisar condiciones','No indicado: confirmar en el contrato'],
'it': ['Tutti','Luogo di registrazione','Tipo di voce','Esperienza','Offerte retribuite aperte','Nessuna offerta aperta corrisponde ai filtri.','Acting UK ha controllato le fonti degli annunci; i datori di lavoro non sono stati verificati in modo indipendente. Verificare compenso, condizioni e requisiti prima di candidarsi.','Compenso indicato','Vedi l’annuncio originale e candidati','Scadenza','Scadenza non indicata; verificare disponibilità','Fonte controllata','Testo originale',
'Da remoto','Studio / in presenza','Ibrido','Non indicato','Animazione','Dramma audio','Audiolibro','Pubblicità','Doppiaggio','Videogiochi','Narrazione','Altra interpretazione vocale','Tutti i livelli','Principianti benvenuti','Esperienza professionale richiesta','Non indicato','IA / uso della voce','Uso dell’IA espressamente vietato','Uso dell’IA soggetto alle condizioni di licenza indicate','Uso dell’IA richiesto – esaminare le condizioni','Non indicato – confermare nel contratto'],
'uk': ['Усі','Місце запису','Вид озвучення','Досвід','Відкриті оплачувані пропозиції','Відкритих пропозицій за цими фільтрами немає.','Acting UK перевірив джерела оголошень; роботодавців окремо не перевірено. Перед заявкою уточніть оплату, умови та вимоги.','Заявлена оплата','Переглянути оригінал і подати заявку','Кінцевий термін','Термін не вказано; перевірте наявність','Джерело перевірено','Оригінальне формулювання',
'Дистанційно','Студія / очно','Гібридно','Не вказано','Анімація','Аудіодрама','Аудіокнига','Реклама','Дубляж','Відеогра','Нарація','Інше голосове виконання','Усі рівні досвіду','Початківців вітають','Потрібен професійний досвід','Не вказано','ШІ / використання голосу','Використання ШІ прямо заборонене','Використання ШІ за вказаними умовами ліцензії','Потрібне використання ШІ — уважно перевірте умови','Не вказано — уточніть у договорі'],
'ja': ['すべて','収録場所','声の仕事の種類','経験','募集中の有給案件','この条件に該当する募集中の案件はありません。','Acting UK は募集元の告知を確認していますが、雇用主の独自審査は行っていません。応募前に報酬・条件・資格を確認してください。','掲載報酬','元の募集を確認して応募','締切','締切の記載なし。募集状況を確認','情報源確認日','原文表記',
'リモート','スタジオ / 対面','ハイブリッド','記載なし','アニメーション','オーディオドラマ','オーディオブック','広告','吹き替え','ゲーム','ナレーション','その他の声の演技','すべての経験レベル','初心者歓迎','実務経験が必要','記載なし','AI / 声の利用','AI 利用を明示的に禁止','AI 利用は記載されたライセンス条件に従う','AI 利用を求める募集。条件を慎重に確認','記載なし。契約で確認'],
'ko': ['전체','녹음 장소','음성 연기 유형','경력','지원 가능한 유급 모집','이 필터에 맞는 모집이 없습니다.','Acting UK는 원 게시물을 확인했으나 고용주를 독립적으로 검증하지 않았습니다. 지원 전 보수, 조건, 자격을 확인하세요.','공고 보수','원래 공고에서 확인 및 지원','마감일','마감일 미기재: 모집 여부 확인','출처 확인일','원문 표기',
'원격','스튜디오 / 대면','혼합형','미기재','애니메이션','오디오 드라마','오디오북','광고','더빙','게임','내레이션','기타 음성 연기','모든 경력 수준','초보자 환영','전문 경력 필요','미기재','AI / 음성 사용','AI 사용을 명시적으로 금지','명시된 라이선스 조건에 따라 AI 사용','AI 사용 요청: 조건을 신중히 확인','미기재: 계약서에서 확인'],
'zh-cn': ['全部','录音地点','配音类型','经验','开放中的有薪机会','没有符合筛选条件的开放岗位。','Acting UK 核对了原始招聘公告，但未独立审查雇主。申请前请确认报酬、条款和资格。','公告所列报酬','查看原公告并申请','截止日期','未公布截止日期，请确认仍接受申请','来源核对日期','原文表述',
'远程','录音棚 / 现场','混合方式','未说明','动画','广播剧','有声书','广告','译制配音','游戏','旁白','其他声音表演','不限经验水平','欢迎初学者','需要专业经验','未说明','AI / 声音使用','明确禁止 AI 使用','AI 使用须遵守所列授权条款','要求使用 AI，请仔细核对条款','未说明，请在合同中确认'],
}
PAY_TRANSLATIONS = {'US$350–1,800 flat per role': ('350–1.800 US$ pauschal pro Rolle', '350–1 800 $ US forfaitaires par rôle', '350–1.800 US$ fijos por papel', '350–1.800 US$ a forfait per ruolo', '350–1 800 дол. США фіксовано за роль', '1役につき350～1,800米ドルの固定報酬', '배역당 350~1,800달러(미국) 정액', '每个角色固定报酬350–1,800美元'), '$200/hour (currency not specified)': ('200 $ pro Stunde (Währung nicht angegeben)', '200 $/heure (devise non précisée)', '200 $/hora (moneda no especificada)', '200 $/ora (valuta non indicata)', '200 $/година (валюту не вказано)', '1時間200ドル（通貨の指定なし）', '시간당 200달러(통화 미표기)', '每小时 $200（未注明货币种类）'), 'US$600': ('600 US$', '600 $ US', '600 US$', '600 US$', '600 дол. США', '600米ドル', '600달러(미국)', '600美元'), 'Paid; rate not published': ('Bezahlt; Satz nicht veröffentlicht', 'Rémunéré ; tarif non publié', 'Remunerado; tarifa no publicada', 'Retribuito; compenso non pubblicato', 'Оплачувана робота; ставка не оприлюднена', '有給、報酬額は未公表', '유급, 보수 금액 미공개', '有报酬，金额未公布'), '$1 per line; $25 minimum (currency not specified)': ('1 $ pro Zeile; mindestens 25 $ (Währung nicht angegeben)', '1 $ par réplique ; minimum 25 $ (devise non précisée)', '1 $ por línea; mínimo 25 $ (moneda no especificada)', '1 $ a battuta; minimo 25 $ (valuta non indicata)', '1 $ за репліку; щонайменше 25 $ (валюту не вказано)', '1台詞1ドル、最低25ドル（通貨の指定なし）', '대사 1줄당 1달러, 최소 25달러(통화 미표기)', '每句 $1，最低 $25（未注明货币种类）'), '€250–300 flat': ('250–300 € pauschal', '250–300 € forfaitaires', '250–300 € fijos', '250–300 € a forfait', '250–300 євро фіксовано', '250～300ユーロの固定報酬', '250~300유로 정액', '固定报酬250–300欧元'), 'US$700 lead; US$50 supporting': ('700 US$ Hauptrolle; 50 US$ Nebenrolle', '700 $ US rôle principal ; 50 $ US rôle secondaire', '700 US$ papel principal; 50 US$ papel secundario', '700 US$ ruolo principale; 50 US$ ruolo secondario', '700 дол. США за головну роль; 50 дол. США за другорядну', '主役700米ドル、脇役50米ドル', '주연 700달러(미국), 조연 50달러(미국)', '主角700美元；配角50美元')}
ANON_EMPLOYER = ('Unabhängiger Entwickler (Name nicht veröffentlicht)', 'Développeur indépendant (nom non publié)', 'Desarrollador independiente (nombre no publicado)', 'Sviluppatore indipendente (nome non pubblicato)', 'Незалежний розробник (ім’я не оприлюднене)', '個人開発者（名前非公開）', '독립 개발자(이름 미공개)', '独立开发者（姓名未公开）')
LOCALE_ORDER=('de','fr','es','it','uk','ja','ko','zh-cn')
def localized_pay(x,locale):
    value=x["voice"]["pay"]
    return PAY_TRANSLATIONS[value][LOCALE_ORDER.index(locale)] if locale in LOCALE_ORDER and value in PAY_TRANSLATIONS else value
def localized_org(x,locale):
    value=x["organization"]
    if value=="Independent developer (name not published)" and locale in LOCALE_ORDER:
        return ANON_EMPLOYER[LOCALE_ORDER.index(locale)]
    return value

MODES=('remote','studio','hybrid','unspecified')
TYPES=('animation','audio-drama','audiobook','commercial','dubbing','game','narration','other')
EXPERIENCE=('open','beginner','professional','unspecified')
AI=('prohibited','licensed','requested','unspecified')
GROUPS=(('mode',MODES,13),('type',TYPES,17),('experience',EXPERIENCE,25))
BLOCKED_HOSTS={'backstage.com','castingcallback.com'}
MAIN=re.compile(r'(<div\s+class="voice-jobs-main"[^>]*>\s*<h3[^>]*>.*?</h3>\s*)<p[^>]*>.*?</p>(\s*<a\s+class="voice-primary"[^>]*>.*?</a>)',re.S)
def e(s): return html.escape(str(s),quote=True)
def validate_voice(x,valid_day):
    if 'voice' not in x:return
    v=x['voice']
    if not isinstance(v,dict) or x['kind']!='casting' or x.get('event'):
        raise ValueError('Voice metadata must be a paid performance casting: '+x['id'])
    for key,keys in (('mode',MODES),('type',TYPES),('experience',EXPERIENCE),('ai',AI)):
        if v.get(key) not in keys:raise ValueError('Invalid voice '+key+': '+x['id'])
    if not isinstance(v.get('pay'),str) or not v['pay'].strip() or len(v['pay'])>200:
        raise ValueError('Voice advertised pay required: '+x['id'])
    if v.get('verifiedOn') is not None and not valid_day(v['verifiedOn']):
        raise ValueError('Invalid voice source check date: '+x['id'])
    if not x.get('date') and not v.get('verifiedOn'):
        raise ValueError('Rolling voice notice requires own source recheck date: '+x['id'])
    if v.get('sourceKind') not in (None,'original','public-platform'):
        raise ValueError('Invalid voice source kind: '+x['id'])
    host=urlsplit(x['url']).hostname.lower()
    if any(host==b or host.endswith('.'+b) for b in BLOCKED_HOSTS):
        raise ValueError('Restricted platform cannot be copied into voice hub: '+x['id'])
def selection(data,expire,now):
    seen=set();out=[]
    for x in data['records']:
        if 'voice' not in x:continue
        cut,kind=expire(x,data['checked'])
        if cut<=now:continue
        u=urlsplit(x['url'])
        identity=(u.netloc.lower(),u.path.rstrip('/'),u.query,x['title'].casefold().strip(),x['organization'].casefold().strip())
        if identity in seen:raise ValueError('Duplicate live voice role: '+x['id'])
        seen.add(identity);out.append((cut,x,kind))
    return sorted(out,key=lambda r:(r[0],r[1]['id']))
def render_card(x,cut,kind,locale,labels,checked,titles,copies,date_label,local_place,uk_time):
    v=x['voice']; key=x['id']; title=x['title'] if locale=='en' else titles.get(key)
    summary=x['summary'] if locale=='en' else copies.get(key)
    if not title or not summary:
        raise ValueError('Missing reviewed voice card copy: '+locale+' '+key)
    attrs=' '.join(f'data-voice-{k}="{e(v[k])}"' for k in ('mode','type','experience'))
    date=x.get('date')
    deadline=(e(labels[9])+': <time datetime="'+e(date)+'">'+e(date_label(date,locale)+(' · '+x['time']+' '+uk_time[locale] if x.get('time') else ''))+'</time>') if date else e(labels[10])
    mode=labels[13+MODES.index(v["mode"])]
    location=local_place(x["location"],locale)
    place=mode if mode==location else (location if x["location"]=="Remote, including UK" else mode+" · "+location)
    rows=[f'{e(labels[1])}: {e(place)}',
          f'{e(labels[2])}: {e(labels[17+TYPES.index(v["type"])])}',
          f'{e(labels[3])}: {e(labels[25+EXPERIENCE.index(v["experience"])])}',
          f'{e(labels[7])}: {e(localized_pay(x,locale))}'+(' ('+e(labels[12])+')' if locale!='en' and v["pay"] not in PAY_TRANSLATIONS else ''),
          deadline,
          f'{e(labels[29])}: {e(labels[30+AI.index(v["ai"])])}',
          f'{e(labels[11])}: <time datetime="{e(v.get("verifiedOn",checked))}">{e(date_label(v.get("verifiedOn",checked),locale))}</time>']
    return (f'<article id="voice-{e(key)}" class="voice-job-card" data-job-kind="casting" data-job-expires="{cut}" data-job-expiry-kind="{kind}" {attrs}>'
            f'<h4 id="voice-title-{e(key)}">{e(title)}</h4><p class="voice-job-company">{e(localized_org(x,locale))}</p>'
            '<ul class="voice-job-meta">'+''.join('<li>'+r+'</li>' for r in rows)+'</ul>'
            f'<p>{e(summary)}</p><p><a class="voice-job-apply" aria-label="{e(labels[8])} — {e(title)}" href="{e(x["url"])}" target="_blank" rel="noopener noreferrer">{e(labels[8])}</a></p></article>')
def transform(page,data,locale,titles,copies,now,expire,date_label,local_place,uk_time):
    if 'data-voice-rendered="true"' in page:raise ValueError('Voice board overlay applied twice')
    labels=LABELS[locale]; available=selection(data,expire,now)
    filters=[]
    for i,(group,keys,offset) in enumerate(GROUPS,1):
        seen={x['voice'][group] for _,x,_ in available}
        if len(seen)<2:continue
        options=f'<option value="all">{e(labels[0])}</option>'+''.join(f'<option value="{k}">{e(labels[offset+j])}</option>' for j,k in enumerate(keys) if k in seen)
        filters.append(f'<label><span id="voice-job-filter-label-{group}">{e(labels[i])}</span><select aria-labelledby="voice-job-filter-label-{group}" aria-controls="voice-job-grid" data-voice-filter="{group}">{options}</select></label>')
    controls='<div class="voice-job-filters" data-voice-filters hidden>'+''.join(filters)+'</div>'
    cards=''.join(render_card(x,cut,kind,locale,labels,data['checked'],titles,copies,date_label,local_place,uk_time) for cut,x,kind in available)
    rendered=(f'<div data-voice-rendered="true"><p>{e(labels[6])}</p><p id="voice-job-count" role="status" aria-live="polite" aria-atomic="true">{e(labels[4])}: <span data-voice-count>{len(available)}</span></p>'
              +controls+f'<p id="voice-filter-empty"'+(' hidden' if available else '')+'>'+e(labels[5])+'</p><div id="voice-job-grid">'+cards+'</div></div>')
    output,n=MAIN.subn(lambda m:m[1]+rendered+m[2],page,count=1)
    if n!=1:
        # The normal localisation builder emits explicit noindex availability notices if
        # a locale is unavailable; do not fabricate translated content into such a notice.
        if locale!='en' and re.search(r'<meta\b[^>]*name="robots"[^>]*content="[^"]*noindex',page,re.I): return None
        raise ValueError('Voice board placeholder missing for '+locale)
    return output
def render_site(site,data,packs,summaries,now,expire,date_label,local_place,uk_time):
    built=[]
    for locale in LABELS:
        path=site/('' if locale=='en' else locale)/'voice-acting-jobs/index.html'
        if not path.is_file():
            if locale=='en':raise ValueError('Voice desk missing from export')
            continue
        output=transform(path.read_text(encoding='utf-8'),data,locale,packs.get(locale,{}),summaries.get(locale,{}),now,expire,date_label,local_place,uk_time)
        if output is not None:
            path.write_text(output,encoding='utf-8');built.append(locale)
    print('Rendered voice desk on '+str(len(built))+' editions')
