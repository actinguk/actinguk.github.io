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
PAY_TRANSLATIONS = {'US$350–1,800 flat per role': ('350–1.800 US$ pauschal pro Rolle', '350–1 800 $ US forfaitaires par rôle', '350–1.800 US$ fijos por papel', '350–1.800 US$ a forfait per ruolo', '350–1 800 дол. США фіксовано за роль', '1役につき350～1,800米ドルの固定報酬', '배역당 350~1,800달러(미국) 정액', '每个角色固定报酬350–1,800美元'), '$200/hour (currency not specified)': ('200 $ pro Stunde (Währung nicht angegeben)', '200 $/heure (devise non précisée)', '200 $/hora (moneda no especificada)', '200 $/ora (valuta non indicata)', '200 $/година (валюту не вказано)', '1時間200ドル（通貨の指定なし）', '시간당 200달러(통화 미표기)', '每小时 $200（未注明货币种类）'), 'US$600': ('600 US$', '600 $ US', '600 US$', '600 US$', '600 дол. США', '600米ドル', '600달러(미국)', '600美元'), 'Paid; rate not published': ('Bezahlt; Satz nicht veröffentlicht', 'Rémunéré ; tarif non publié', 'Remunerado; tarifa no publicada', 'Retribuito; compenso non pubblicato', 'Оплачувана робота; ставка не оприлюднена', '有給、報酬額は未公表', '유급, 보수 금액 미공개', '有报酬，金额未公布'), '$1 per line; $25 minimum (currency not specified)': ('1 $ pro Zeile; mindestens 25 $ (Währung nicht angegeben)', '1 $ par réplique ; minimum 25 $ (devise non précisée)', '1 $ por línea; mínimo 25 $ (moneda no especificada)', '1 $ a battuta; minimo 25 $ (valuta non indicata)', '1 $ за репліку; щонайменше 25 $ (валюту не вказано)', '1台詞1ドル、最低25ドル（通貨の指定なし）', '대사 1줄당 1달러, 최소 25달러(통화 미표기)', '每句 $1，最低 $25（未注明货币种类）'), '€250–300 flat': ('250–300 € pauschal', '250–300 € forfaitaires', '250–300 € fijos', '250–300 € a forfait', '250–300 євро фіксовано', '250～300ユーロの固定報酬', '250~300유로 정액', '固定报酬250–300欧元'), 'US$700 lead; US$50 supporting': ('700 US$ Hauptrolle; 50 US$ Nebenrolle', '700 $ US rôle principal ; 50 $ US rôle secondaire', '700 US$ papel principal; 50 US$ papel secundario', '700 US$ ruolo principale; 50 US$ ruolo secondario', '700 дол. США за головну роль; 50 дол. США за другорядну', '主役700米ドル、脇役50米ドル', '주연 700달러(미국), 조연 50달러(미국)', '主角700美元；配角50美元'), '$150 initially; at least four additional sessions at $150 minimum each (currency not specified)': ('150 $ zunächst; mindestens vier weitere Aufnahmen zu je mindestens 150 $ (Währung nicht angegeben)', '150 $ initialement ; au moins quatre séances supplémentaires à 150 $ minimum chacune (devise non précisée)', '150 $ inicialmente; al menos cuatro sesiones adicionales a un mínimo de 150 $ cada una (moneda no especificada)', '150 $ iniziali; almeno quattro sessioni aggiuntive da almeno 150 $ ciascuna (valuta non indicata)', '150 $ спочатку; щонайменше чотири додаткові сесії по 150 $ або більше (валюту не вказано)', '初回150ドル、追加4回以上は各回最低150ドル （通貨の指定なし）', '첫 작업 150달러, 추가 녹음 최소 4회 각각 150달러 이상 (통화 미표기)', '首轮 $150，至少四次后续录音，每次最低 $150 （未注明货币种类）'), 'US$10–25 per hour, according to role': ('10–25 US-Dollar pro Stunde, je nach Rolle', '10 à 25 $ US de l’heure, selon le rôle', '10–25 USD por hora, según el papel', '10–25 USD l’ora, secondo il ruolo', '10–25 доларів США за годину залежно від ролі', '役により時給10～25米ドル', '역할에 따라 시간당 미화 10~25달러', '按角色每小时10至25美元'), '€40 flat': ('40 € pauschal', '40 € au forfait', '40 € de tarifa fija', '40 € forfettari', '40 € одноразово', '一律40ユーロ', '고정 40유로', '固定报酬40欧元'), '$200/hour (two-hour minimum); $100 standalone small roles (currency not specified)': ('200 $/Stunde (mindestens zwei Stunden); 100 $ pro eigenständiger Nebenrolle (Dollarwährung nicht angegeben)', '200 $/heure (minimum deux heures); 100 $ par petit rôle indépendant (devise du dollar non précisée)', '200 $/hora (mínimo dos horas); 100 $ por papel menor independiente (divisa del dólar no especificada)', '200 $/ora (minimo due ore); 100 $ per parte minore a sé stante (valuta del dollaro non specificata)', '200 $/год (мінімум дві години); 100 $ за окрему малу роль (валюту долара не вказано)', '時給200ドル（最低2時間）、単独の小役100ドル（ドルの通貨は未指定）', '시간당 200달러(최소 2시간), 단독 소규모 배역 100달러(달러 통화 종류 미명시)', '$200/小时（至少两小时）；独立小角色每个$100（具体币种未注明）'), 'US$50 per finished audio minute': ('50 US-Dollar pro fertiger Audiominute', '50 $ US par minute audio finalisée', '50 USD por minuto de audio terminado', '50 USD per minuto di audio finito', '50 доларів США за хвилину готового аудіо', '完成音声1分につき50米ドル', '완성 음성 1분당 미화 50달러', '每分钟成品音频50美元'), 'US$30 flat, via PayPal on completion': ('30 US-Dollar pauschal, per PayPal nach Fertigstellung', '30 $ US au forfait, par PayPal à la fin', '30 USD de tarifa fija, por PayPal al finalizar', '30 USD a forfait, tramite PayPal a lavoro concluso', '30 доларів США одноразово, через PayPal після виконання', '一律30米ドル、収録完了後にPayPalで支払い', '고정 미화 30달러, 완료 후 PayPal 지급', '固定30美元，完成后通过PayPal支付'), 'Paid freelance contract; rate agreed individually': ('Bezahlter freier Vertrag; Honorar individuell vereinbart', 'Contrat indépendant rémunéré ; tarif convenu individuellement', 'Contrato autónomo remunerado; tarifa acordada individualmente', 'Contratto freelance retribuito; compenso concordato individualmente', 'Оплачуваний позаштатний контракт; ставку погоджують індивідуально', '有償業務委託、報酬は個別合意', '유급 프리랜서 계약, 보수 개별 협의', '有偿自由职业合同，报酬单独商定'), 'Paid per project; rate not stated': ('Projektbezogenes Honorar; Höhe nicht genannt', 'Rémunération par projet ; tarif non précisé', 'Remuneración por proyecto; tarifa no indicada', 'Compenso per progetto; importo non indicato', 'Оплата за проєкт; ставку не вказано', '案件ごとの報酬、金額は未公表', '프로젝트별 지급, 보수 액수 미기재', '按项目付费，金额未说明'), 'Competitive project rates; amount not stated': ('Wettbewerbsfähiges Projekthonorar; Höhe nicht genannt', 'Tarifs compétitifs par projet ; montant non indiqué', 'Tarifas competitivas por proyecto; importe no indicado', 'Compensi competitivi per progetto; importo non indicato', 'Конкурентна оплата за проєкт; сума не вказана', '競争力のある案件報酬、金額は未公表', '경쟁력 있는 프로젝트 보수, 액수 미공개', '具有竞争力的项目报酬，金额未公布'), 'US$165 per finished hour; payable on completion': ('165 US-Dollar je fertige Audiostunde; zahlbar bei Fertigstellung', '165 $ US par heure audio finale ; paiement à la livraison', '165 USD por hora de audio terminado; pago al finalizar', '165 USD per ora di audio finito; pagamento al completamento', '165 доларів США за готову годину аудіо; оплата після завершення', '完成音源1時間につき165米ドル、完了時支払い', '완성 오디오 1시간당 165미국달러, 완료 후 지급', '每成品音频小时165美元，完成后支付'), 'US$150 per finished hour; payable on completion': ('150 US-Dollar je fertige Audiostunde; zahlbar bei Fertigstellung', '150 $ US par heure audio finale ; paiement à la livraison', '150 USD por hora de audio terminado; pago al finalizar', '150 USD per ora di audio finito; pagamento al completamento', '150 доларів США за готову годину аудіо; оплата після завершення', '完成音源1時間につき150米ドル、完了時支払い', '완성 오디오 1시간당 150미국달러, 완료 후 지급', '每成品音频小时150美元，完成后支付'), '£140 for four prequel episodes including rush bonus; £2 per line for main series': ('140 £ für vier Prequel-Folgen inkl. Eilbonus; 2 £ pro Zeile in der Hauptserie', '140 £ pour quatre épisodes préquelles, prime incluse ; 2 £ par réplique dans la série principale', '140 £ por cuatro episodios de precuela, bonificación incluida; 2 £ por línea en la serie principal', '140 £ per quattro puntate prequel, bonus incluso; 2 £ a battuta nella serie principale', '140 £ за чотири епізоди приквелу з бонусом; 2 £ за репліку в основному серіалі', '前日譚4話140ポンド（特急ボーナス込み）、本編は1セリフ2ポンド', '프리퀄 4편 총 140파운드(긴급 보너스 포함), 본편 대사 한 줄당 2파운드', '前传四集共140英镑（含加急奖金），正剧每句台词2英镑'), 'US$165 per finished hour; 30% paid upfront': ('165 US-Dollar je fertige Audiostunde; 30 % im Voraus', '165 $ US par heure audio finale ; 30 % à l’avance', '165 USD por hora de audio terminado; 30 % por adelantado', '165 USD per ora di audio finito; 30% anticipato', '165 доларів США за готову годину аудіо; 30% авансом', '完成音源1時間につき165米ドル、30%前払い', '완성 오디오 1시간당 165미국달러, 30% 선지급', '每成品音频小时165美元，预付30%'), '$25–200 for most roles; currency unspecified': ('25–200 $ für die meisten Rollen; Währung nicht genannt', '25–200 $ pour la plupart des rôles ; devise non précisée', '25–200 $ para la mayoría de los papeles; moneda no especificada', '25–200 $ per la maggior parte dei ruoli; valuta non indicata', '25–200 $ для більшості ролей; валюту не зазначено', '多くの役で25〜200ドル（通貨の種類は未記載）', '대부분 배역 25~200달러(통화 종류 미기재)', '大多数角色25–200 $（未明确币种）')}
PAY_TRANSLATIONS.update({'US$20–390 flat per role': ('20–390 US$ pauschal je Rolle', '20–390 $ US forfaitaires par rôle', '20–390 US$ fijos por papel', '20–390 USD forfettari per ruolo', '20–390 дол. США фіксовано за роль', '1役につき20～390米ドルの固定報酬', '배역당 미화 20~390달러 정액', '每个角色固定报酬20–390美元'), '€30 flat for both clips': ('30 € pauschal für beide Clips', '30 € forfaitaires pour les deux clips', '30 € de tarifa fija por ambos vídeos', '30 € a forfait per entrambi i video', '30 євро фіксовано за два ролики', '2本合わせて30ユーロの固定報酬', '두 영상 총 30유로 정액', '两部短片固定报酬30欧元')})
ANON_PRODUCER = ('Unabhängiger Produzent (Name nicht veröffentlicht)', 'Producteur indépendant (nom non publié)', 'Productor independiente (nombre no publicado)', 'Produttore indipendente (nome non pubblicato)', 'Незалежний продюсер (ім’я не оприлюднене)', '個人制作者（名前非公開）', '독립 제작자(이름 미공개)', '独立制作人（姓名未公开）')
ANON_EMPLOYER = ('Unabhängiger Entwickler (Name nicht veröffentlicht)', 'Développeur indépendant (nom non publié)', 'Desarrollador independiente (nombre no publicado)', 'Sviluppatore indipendente (nome non pubblicato)', 'Незалежний розробник (ім’я не оприлюднене)', '個人開発者（名前非公開）', '독립 개발자(이름 미공개)', '独立开发者（姓名未公开）')
PAY_TRANSLATIONS.update({'US$15–75 flat per character': ('15–75 US$ pauschal je Figur', '15–75 $ US forfaitaires par personnage', '15–75 US$ fijos por personaje', '15–75 US$ a forfait per personaggio', '15–75 дол. США за персонажа', '1キャラクター15～75米ドルの固定報酬', '캐릭터당 15~75달러 정액', '每个角色固定15–75美元'), 'US$100–250 flat per role': ('100–250 US$ pauschal je Rolle', '100–250 $ US forfaitaires par rôle', '100–250 US$ fijos por papel', '100–250 US$ a forfait per ruolo', '100–250 дол. США за роль', '1役100～250米ドルの固定報酬', '배역당 100~250달러 정액', '每个角色固定100–250美元')})

PAY_TRANSLATIONS.update({'US$50–100 flat per role': ('50–100 US$ pauschal pro Rolle', '50–100 $ US forfaitaires par rôle', '50–100 US$ fijos por papel', '50–100 US$ a forfait per ruolo', '50–100 дол. США за роль', '1役50～100米ドル', '배역당 미화 50~100달러', '每角固定50–100美元'), '€1,000 flat': ('1.000 € pauschal', '1 000 € forfaitaires', '1.000 € fijos', '1.000 € a forfait', '1 000 євро фіксовано', '固定1,000ユーロ', '고정 1,000유로', '固定1,000欧元'), 'US$100 flat per role': ('100 US$ pauschal pro Rolle', '100 $ US forfaitaires par rôle', '100 US$ fijos por papel', '100 US$ a forfait per ruolo', '100 дол. США за роль', '1役100米ドル', '배역당 미화 100달러', '每角固定100美元'), 'US$45 supporting; US$105 lead': ('45 US$ Nebenrolle; 105 US$ Hauptrolle', '45 $ US secondaire ; 105 $ US principal', '45 US$ secundario; 105 US$ principal', '45 US$ secondario; 105 US$ protagonista', '45 дол. США другорядна; 105 головна', '脇役45米ドル、主役105米ドル', '조연 미화 45달러, 주연 105달러', '配角45美元；主角105美元'), 'US$75 flat': ('75 US$ pauschal', '75 $ US forfaitaires', '75 US$ fijos', '75 US$ a forfait', '75 дол. США фіксовано', '固定75米ドル', '고정 미화 75달러', '固定75美元'), 'US$20 flat': ('20 US$ pauschal', '20 $ US forfaitaires', '20 US$ fijos', '20 US$ a forfait', '20 дол. США фіксовано', '固定20米ドル', '고정 미화 20달러', '固定20美元'), 'US$30–40 flat per lead': ('30–40 US$ pauschal pro Hauptrolle', '30–40 $ US forfaitaires par rôle principal', '30–40 US$ fijos por papel principal', '30–40 US$ a forfait per ruolo principale', '30–40 дол. США за головну роль', '主要1役30～40米ドル', '주연당 미화 30~40달러', '每个主角固定30–40美元'), 'US$1 per line; US$25 minimum per completed contract': ('1 US$ pro Zeile; mindestens 25 US$ pro abgeschlossenem Vertrag', '1 $ US par réplique ; minimum 25 $ US par contrat achevé', '1 US$ por frase; mínimo 25 US$ por contrato completado', '1 US$ a battuta; minimo 25 US$ per contratto completato', '1 дол. США за репліку; мінімум 25 дол. США за виконаний контракт', '1台詞1米ドル、完了契約当たり最低25米ドル', '대사당 미화 1달러, 계약 완료당 최소 25달러', '每句1美元，完成合同最低25美元'), 'US$100 per hour': ('100 US-Dollar pro Stunde', '100 $ US par heure', '100 USD por hora', '100 USD all’ora', '100 доларів США за годину', '時給100米ドル', '시간당 미화 100달러', '每小时100美元')})

PAY_TRANSLATIONS.update({'€50 hourly': ('50 €/Stunde', '50 €/heure', '50 €/hora', '50 €/ora', '50 євро/год', '時給50ユーロ', '시간당 50유로', '每小时50欧元'), 'US$20 hourly': ('20 US$/Stunde', '20 $ US/heure', '20 US$/hora', '20 US$/ora', '20 дол. США/год', '時給20米ドル', '시간당 미화 20달러', '每小时20美元'), 'US$300 flat': ('300 US$ pauschal', '300 $ US forfaitaires', '300 US$ fijos', '300 US$ a forfait', '300 дол. США фіксовано', '固定300米ドル', '고정 미화 300달러', '固定300美元')})

PAY_TRANSLATIONS.update({'€18 flat': ('18 € pauschal', '18 € forfaitaires', '18 € fijos', '18 € a forfait', '18 євро фіксовано', '固定18ユーロ', '고정 18유로', '固定18欧元'), '€45–90 flat per role': ('45–90 € pauschal je Rolle', '45–90 € forfaitaires par rôle', '45–90 € fijos por papel', '45–90 € a forfait per ruolo', '45–90 євро фіксовано за роль', '1役45～90ユーロの固定報酬', '배역당 45~90유로 정액', '每个角色固定45–90欧元'), 'US$25 per hour': ('25 US-Dollar pro Stunde', '25 $ US par heure', '25 USD por hora', '25 USD all’ora', '25 доларів США за годину', '時給25米ドル', '시간당 미화 25달러', '每小时25美元')})

LOCALE_ORDER=('de','fr','es','it','uk','ja','ko','zh-cn')
def localized_pay(x,locale):
    value=x["voice"]["pay"]
    return PAY_TRANSLATIONS[value][LOCALE_ORDER.index(locale)] if locale in LOCALE_ORDER and value in PAY_TRANSLATIONS else value
def localized_org(x,locale):
    value=x["organization"]
    if value=="Independent producer (name not published)" and locale in LOCALE_ORDER:
        return ANON_PRODUCER[LOCALE_ORDER.index(locale)]
    if value=="Independent developer (name not published)" and locale in LOCALE_ORDER:
        return ANON_EMPLOYER[LOCALE_ORDER.index(locale)]
    return value

EXTRA_LABELS={'en': ('Minimum individual roles advertised', 'Advertised roles', 'Ongoing freelance recruitment; individual assignments are not guaranteed.'), 'de': ('Mindestens ausgeschriebene Einzelrollen', 'Ausgeschriebene Rollen', 'Laufende freie Rekrutierung; einzelne Aufträge sind nicht garantiert.'), 'fr': ('Nombre minimal de rôles annoncés', 'Rôles annoncés', 'Recrutement indépendant permanent ; missions individuelles non garanties.'), 'es': ('Número mínimo de papeles anunciados', 'Papeles anunciados', 'Selección continua de profesionales autónomos; no se garantizan encargos individuales.'), 'it': ('Numero minimo di ruoli annunciati', 'Ruoli annunciati', 'Reclutamento freelance continuativo; i singoli incarichi non sono garantiti.'), 'uk': ('Щонайменше окремих оголошених ролей', 'Оголошені ролі', 'Постійний набір позаштатних виконавців; окремі завдання не гарантовано.'), 'ja': ('明示された個別役数（最低）', '募集役数', '継続的な業務委託募集。個別案件の受注を保証するものではありません。'), 'ko': ('명시된 개별 배역 수(최소)', '공고된 배역', '지속적인 프리랜서 모집이며 개별 작업이 보장되지는 않습니다.'), 'zh-cn': ('明确列出的角色数（至少）', '招募角色数', '持续招募自由职业者；不保证获得具体项目。')}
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
    if 'roleCount' in v and (type(v['roleCount']) is not int or not 1<=v['roleCount']<=1000):
        raise ValueError('Invalid advertised role count: '+x['id'])
    if 'recruitment' in v and type(v['recruitment']) is not bool:raise ValueError('Invalid recruitment flag')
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
    attrs+=f' data-voice-role-count="{v.get("roleCount",0)}"'
    date=x.get('date')
    deadline=(e(labels[9])+': <time datetime="'+e(date)+'">'+e(date_label(date,locale)+(' · '+x['time']+' '+uk_time[locale] if x.get('time') else ''))+'</time>') if date else e(labels[10])
    mode=labels[13+MODES.index(v["mode"])]
    location=local_place(x["location"],locale)
    place=mode if mode==location else (location if v["mode"]=="remote" and x["location"].startswith("Remote") else mode+" · "+location)
    rows=[f'{e(labels[1])}: {e(place)}',
          f'{e(labels[2])}: {e(labels[17+TYPES.index(v["type"])])}',
          f'{e(labels[3])}: {e(labels[25+EXPERIENCE.index(v["experience"])])}',
          f'{e(labels[7])}: {e(localized_pay(x,locale))}'+(' ('+e(labels[12])+')' if locale!='en' and v["pay"] not in PAY_TRANSLATIONS else ''),
          deadline,
          f'{e(labels[29])}: {e(labels[30+AI.index(v["ai"])])}',
          f'{e(labels[11])}: <time datetime="{e(v.get("verifiedOn",checked))}">{e(date_label(v.get("verifiedOn",checked),locale))}</time>']
    if v.get('roleCount'): rows.append(f'{e(EXTRA_LABELS[locale][1])}: {v["roleCount"]}')
    if v.get('recruitment'): rows.append(e(EXTRA_LABELS[locale][2]))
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
    roles=sum(x["voice"].get("roleCount",0) for _,x,_ in available)
    rendered=(f'<div data-voice-rendered="true"><p>{e(labels[6])}</p><p id="voice-job-count" role="status" aria-live="polite" aria-atomic="true">{e(labels[4])}: <span data-voice-count>{len(available)}</span> · {e(EXTRA_LABELS[locale][0])}: <span data-voice-roles>{roles}</span></p>'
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
