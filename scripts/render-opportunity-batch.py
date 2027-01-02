#!/usr/bin/env python3
"""Render compact, dated opportunity cards on the public Jobs editions."""
import argparse
import datetime as dt
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

UK = ZoneInfo("Europe/London")
LOCAL = {
 "en": ("Open auditions", "Jobs", "Join a company and other opportunities", "Paid vacancies", "Open calls, development programmes and participation. A place in a pool does not guarantee work.", "Apply on the official site", "Official details and participation", "Closing", "Next or final session", "Rolling", "Pay not published", "No pay advertised", "English details", "hour", "day", "week", "year", "fee"),
 "de": ("Castings", "Stellen", "Ensembles und weitere Möglichkeiten", "Bezahlte Stellen", "Offene Aufrufe, Förderprogramme und Mitmachangebote. Eine Aufnahme in einen Pool garantiert keine Arbeit.", "Offiziell bewerben", "Offizielle Informationen und Teilnahme", "Frist", "Nächster oder letzter Termin", "Laufend", "Vergütung nicht veröffentlicht", "Keine Vergütung angegeben", "Details auf Englisch", "Std.", "Tag", "Woche", "Jahr", "Honorar"),
 "fr": ("Auditions", "Emplois", "Rejoindre une troupe et autres possibilités", "Postes rémunérés", "Appels ouverts, programmes et participation. Un vivier de candidats ne garantit pas un emploi.", "Postuler sur le site officiel", "Informations officielles et participation", "Date limite", "Prochaine ou dernière séance", "En continu", "Rémunération non publiée", "Rémunération non annoncée", "Détails en anglais", "heure", "jour", "semaine", "an", "cachet"),
 "es": ("Audiciones", "Empleos", "Únete a una compañía y otras oportunidades", "Puestos remunerados", "Convocatorias, programas y participación. Formar parte de una bolsa no garantiza trabajo.", "Solicitar en la web oficial", "Información oficial y participación", "Plazo", "Próxima o última sesión", "Abierto de forma continua", "Remuneración no publicada", "No se indica remuneración", "Detalles en inglés", "hora", "día", "semana", "año", "honorarios"),
 "it": ("Audizioni", "Offerte di lavoro", "Entra in una compagnia e altre opportunità", "Posizioni retribuite", "Bandi, programmi e partecipazione. L'inserimento in un elenco non garantisce lavoro.", "Candidati sul sito ufficiale", "Informazioni ufficiali e partecipazione", "Scadenza", "Prossima o ultima sessione", "Continuativo", "Retribuzione non pubblicata", "Compenso non indicato", "Dettagli in inglese", "ora", "giorno", "settimana", "anno", "compenso"),
 "uk": ("Кастинги", "Вакансії", "Вступ до труп та інші можливості", "Оплачувані вакансії", "Відкриті набори, програми та участь. Реєстрація в кадровому резерві не гарантує роботи.", "Подати заявку на офіційному сайті", "Офіційні відомості та участь", "Кінцевий термін", "Найближча або остання зустріч", "Постійний набір", "Оплату не оприлюднено", "Оплату не зазначено", "Подробиці англійською", "год", "день", "тиждень", "рік", "гонорар"),
 "ja": ("オーディション", "求人", "劇団参加・その他の募集", "有給の求人", "公募、育成プログラム、参加募集。人材登録は仕事を保証するものではありません。", "公式サイトで応募", "公式情報・参加方法", "締切", "次回または最終日程", "随時受付", "報酬は非公開", "報酬の記載なし", "英語の詳細", "時間", "日", "週", "年", "報酬"),
 "ko": ("오디션", "채용", "극단 참여 및 기타 기회", "유급 채용", "공개 모집, 개발 프로그램과 참여 기회입니다. 인력풀에 등록해도 일자리가 보장되지는 않습니다.", "공식 사이트에서 지원", "공식 정보 및 참여 방법", "마감", "다음 또는 마지막 일정", "상시 모집", "보수 미공개", "보수 안내 없음", "영어 상세 정보", "시간", "일", "주", "년", "사례비"),
 "zh-cn": ("试镜", "招聘", "加入剧团及其他机会", "有薪岗位", "公开招募、发展项目及参与机会。加入人才库并不保证获得工作。", "在官方网站申请", "官方信息及参与方式", "截止", "下一场或最后一场", "持续招募", "未公布薪酬", "未注明报酬", "英文详情", "小时", "天", "周", "年", "报酬"),
}
CAST_STORIES = {
 "reallynice-seesaw": "reallynice-seesaw-2027-paid-performer-open-call.html",
 "little-fish-where-lines-drawn": "little-fish-theatre-where-the-lines-are-drawn-casting.html",
 "tair-rafiq-syd-hedgehog": "tair-rafiq-syd-hedgehog-performer-open-call-2027.html",
    "talent-talks-biscuit-host-45954": "talent-talks-biscuit-butler-london-host-2027.html",
}
CARD = re.compile(r'(<article\b[^>]*>)(.*?)</article>', re.S)
HEADING = re.compile(r'<h3\b[^>]*>(.*?)</h3>', re.S)
KEY = re.compile(r'[a-z0-9][a-z0-9-]{1,95}\Z')
MONEY = re.compile(r'£[0-9,.]+(?:[–-]£[0-9,.]+)?')
HUB_ONLY = {"cft-seasonal-backstage-stage-2027","notebook-backstage-team","cft-seasonal-lighting-2027","cft-seasonal-sound-2027"}
YEAR = {"theatre503-interim-executive-director-2027","rada-wigs-hair-makeup-supervisor","theatre-peckham-technical-production-manager","theatre-peckham-technical-operations-manager","camden-stages-of-change-producer","polka-assistant-producer","derby-sound-technician","new-wolsey-data-revenue-manager","orange-tree-artistic-director-co-ceo"}
FTE = {"theatre503-interim-executive-director-2027","theatre-peckham-technical-production-manager","theatre-peckham-technical-operations-manager"}
TERMS = {"uve-central-london-feature-event-extras":"FAA","uve-swansea-tv-court-staff":"FAA","uve-rickmansworth-tv-car-access":"FAA","bttf-tour-wigs-hair-makeup-assistant-2027":"UK Theatre/BECTU", "sports-commercial-remote-narrator-2026":"US$1,500", "sfp-john-proctor-head-hair-makeup":"SOLT/BECTU", "pride-sound":"SOLT/BECTU", "pride-stage":"SOLT/BECTU", "popinjay-stage-crew":"SOLT/BECTU", "popinjay-follow-spot":"SOLT/BECTU", "ssco-indian-dance-performer":"ITC", "bristol-old-vic-stage-management-call":"Equity", "jamie-wilson-mrs-doubtfire-asm-book-cover":"Equity"}
TERMS.update({'uve-central-london-event-men-18-30': 'FAA', 'uve-central-london-event-women-18-30': 'FAA', 'uve-middleton-pub-goers-men': 'PACT/Equity', 'uve-middleton-pub-goers-women': 'PACT/Equity', 'uve-swansea-court-staff-women': 'FAA', 'uve-london-palladium-conductor': 'FAA', 'uve-manchester-tv-gravedigger': 'PACT/Equity', 'jwp-devil-wears-prada-dresser-2027': 'West End'})

MISC_MONEY = {"capital-open-floor-scratch-2027","spill-think-tank-winter-residencies-2027","love-dance-scotland-commission","middle-child-mural-commission","live-theatre-live-writes","southwark-freelance-technician-pool","acting-film-collective-intake","neath-little-theatre-members","echo-youth-theatre-newsies","solomon-skin-deep"}
ADDED = {"en":"Added to Acting UK", "de":"Auf Acting UK seit", "fr":"Ajouté sur Acting UK", "es":"Añadido a Acting UK", "it":"Su Acting UK dal", "uk":"Додано до Acting UK", "ja":"Acting UK 掲載日", "ko":"Acting UK 등록일", "zh-cn":"Acting UK 发布日期"}
BASIC_LOCATION = {
 'Online audition; UK eligibility not stated': ('Online-Vorsprechen; Teilnahme aus dem Vereinigten Königreich nicht angegeben', 'Audition en ligne ; accès depuis le Royaume-Uni non précisé', 'Audición en línea; elegibilidad desde el Reino Unido no indicada', 'Audizione online; ammissibilità dal Regno Unito non indicata', 'Онлайн-проби; допуск із Великої Британії не зазначено', 'オンライン応募、英国からの応募資格は未記載', '온라인 오디션, 영국 지원 자격 미기재', '线上试音；英国申请资格未说明'),
 'Remote; UK eligibility not stated': ('Remote; Teilnahme aus dem Vereinigten Königreich nicht angegeben', 'À distance ; accès depuis le Royaume-Uni non précisé', 'A distancia; elegibilidad desde el Reino Unido no indicada', 'Da remoto; ammissibilità dal Regno Unito non indicata', 'Дистанційно; допуск із Великої Британії не зазначено', 'リモート、英国からの応募資格は未記載', '원격, 영국 지원 자격 미기재', '远程；英国申请资格未说明'),
 'Remote worldwide; UK eligible': ('Weltweit remote; Vereinigtes Königreich zugelassen', 'À distance dans le monde entier ; Royaume-Uni admissible', 'Remoto mundial; Reino Unido admitido', 'Da remoto in tutto il mondo; Regno Unito ammesso', 'Дистанційно в усьому світі; Велика Британія допущена', '世界からリモート、英国応募可', '전 세계 원격, 영국 지원 가능', '全球远程；英国可申请'),
 'Remote; British accent, UK residency not stated': ('Remote; britischer Akzent, Wohnsitz im Vereinigten Königreich nicht angegeben', 'À distance ; accent britannique, résidence au Royaume-Uni non précisée', 'A distancia; acento británico, residencia en Reino Unido no indicada', 'Da remoto; accento britannico, residenza nel Regno Unito non indicata', 'Дистанційно; британський акцент, місце проживання у Великій Британії не зазначено', 'リモート、英国アクセント、英国居住要件は未記載', '원격, 영국 억양, 영국 거주 요건 미기재', '远程；英式口音，未说明英国居住要求'),
 "Online audition": ("Online-Vorsprechen","Audition en ligne","Audición en línea","Audizione online","Онлайн-проби","オンラインオーディション","온라인 오디션","线上试音"),
 "Remote": ("Remote","À distance","A distancia","Da remoto","Дистанційно","リモート","원격","远程"),
 "Remote, including UK": ("Remote, auch im Vereinigten Königreich","À distance, Royaume-Uni inclus","A distancia, incluido Reino Unido","Da remoto, Regno Unito incluso","Дистанційно, зокрема у Великій Британії","英国を含むリモート","영국 포함 원격","远程（包括英国）"),
 "York studio; recording location not stated": ("Studio in York; Aufnahmeort offen","Studio à York ; lieu d’enregistrement non précisé","Estudio en York; lugar de grabación sin indicar","Studio a York; luogo di registrazione non indicato","Студія в Йорку; місце запису не вказано","ヨークのスタジオ。収録場所は記載なし","요크 스튜디오; 녹음 장소 미기재","约克工作室；录音地点未说明"),

 "London": ("London","Londres","Londres","Londra","Лондон","ロンドン","런던","伦敦"),
 "Wales": ("Wales","Pays de Galles","Gales","Galles","Уельс","ウェールズ","웨일스","威尔士"),
 "Scotland": ("Schottland","Écosse","Escocia","Scozia","Шотландія","スコットランド","스코틀랜드","苏格兰"),
 "United Kingdom": ("Vereinigtes Königreich","Royaume-Uni","Reino Unido","Regno Unito","Велика Британія","英国","영국","英国"),
 "UK": ("Vereinigtes Königreich","Royaume-Uni","Reino Unido","Regno Unito","Велика Британія","イギリス","영국","英国"),
 "UK-wide": ("Im ganzen Vereinigten Königreich","Partout au Royaume-Uni","Todo el Reino Unido","In tutto il Regno Unito","По всій Великій Британії","イギリス全域","영국 전역","英国各地"),
 "Bishop’s Stortford rehearsals; schools tour of England": ("Proben in Bishop’s Stortford; Schultournee in England","Répétitions à Bishop’s Stortford ; tournée scolaire en Angleterre","Ensayos en Bishop’s Stortford y gira escolar por Inglaterra","Prove a Bishop’s Stortford e tournée scolastica in Inghilterra","Репетиції в Bishop’s Stortford; шкільні гастролі Англією","ビショップス・ストートフォードで稽古、イングランドの学校を巡演","비숍스 스토트퍼드에서 리허설, 잉글랜드 학교 순회","在 Bishop’s Stortford 排练，巡演英格兰各地学校"),
 "London, hybrid": ("London, hybrid","Londres, hybride","Londres, modalidad híbrida","Londra, modalità ibrida","Лондон, гібридний формат","ロンドン、ハイブリッド勤務","런던, 하이브리드 근무","伦敦，混合办公"),
 "UK cycling tour; London audition": ("Fahrradtournee im Vereinigten Königreich; Vorsprechen in London","Tournée à vélo au Royaume-Uni ; audition à Londres","Gira en bicicleta por el Reino Unido; audición en Londres","Tournée in bicicletta nel Regno Unito; audizione a Londra","Велогастролі Великою Британією; прослуховування в Лондоні","イギリス自転車巡演、ロンドンでオーディション","영국 자전거 순회공연, 런던 오디션","英国自行车巡演，伦敦试镜"),
 "London and Edinburgh in summer": ("London und im Sommer Edinburgh","Londres, puis Édimbourg en été","Londres y Edimburgo en verano","Londra ed Edimburgo in estate","Лондон, улітку також Единбург","ロンドン、夏季はエディンバラ","런던, 여름에는 에든버러","伦敦，夏季在爱丁堡"),
 "UK and Ireland tour": ("Tournee im Vereinigten Königreich und in Irland","Tournée au Royaume-Uni et en Irlande","Gira por el Reino Unido e Irlanda","Tournée nel Regno Unito e in Irlanda","Гастролі Великою Британією та Ірландією","イギリスとアイルランド巡演","영국과 아일랜드 순회공연","英国及爱尔兰巡演"),
 "Dundee, Glasgow and Scottish tour": ("Dundee, Glasgow und Schottland-Tournee","Dundee, Glasgow et tournée en Écosse","Dundee, Glasgow y gira por Escocia","Dundee, Glasgow e tournée in Scozia","Данді, Глазго й гастролі Шотландією","ダンディー、グラスゴー、スコットランド巡演","던디, 글래스고 및 스코틀랜드 순회공연","邓迪、格拉斯哥及苏格兰巡演"),
 "Northern England, hybrid": ("Nordengland, hybrid","Nord de l’Angleterre, travail hybride","Norte de Inglaterra, modalidad híbrida","Nord dell’Inghilterra, modalità ibrida","Північ Англії, гібридний формат","イングランド北部、ハイブリッド勤務","잉글랜드 북부, 하이브리드 근무","英格兰北部，混合办公"),
 "North East England": ("Nordostengland","Nord-Est de l’Angleterre","Nordeste de Inglaterra","Inghilterra nordorientale","Північний Схід Англії","イングランド北東部","잉글랜드 북동부","英格兰东北部"),
 "Community groups": ("Lokale Gruppen","Groupes locaux","Grupos comunitarios","Gruppi locali","Місцеві групи","地域の団体","지역 단체","社区团体"),
}
BASIC_LOCATION.update({'London and Suffolk': ('London und Suffolk', 'Londres et Suffolk', 'Londres y Suffolk', 'Londra e Suffolk', 'Лондон і Саффолк', 'ロンドンとサフォーク', '런던 및 서퍽', '伦敦和萨福克'), 'Suffolk': ('Suffolk', 'Suffolk', 'Suffolk', 'Suffolk', 'Саффолк', 'サフォーク', '서퍽', '萨福克'), 'Edinburgh; London try-outs': ('Edinburgh; Vorsprechen in London', 'Édimbourg ; essais à Londres', 'Edimburgo; pruebas en Londres', 'Edimburgo; provini a Londra', 'Единбург; проби в Лондоні', 'エディンバラ、ロンドンで選考', '에든버러, 런던 심사', '爱丁堡；伦敦选拔'), 'Sunderland': ('Sunderland', 'Sunderland', 'Sunderland', 'Sunderland', 'Сандерленд', 'サンダーランド', '선덜랜드', '桑德兰'), 'Christchurch, Dorset': ('Christchurch, Dorset', 'Christchurch, Dorset', 'Christchurch, Dorset', 'Christchurch, Dorset', 'Крайстчерч, Дорсет', 'ドーセット、クライストチャーチ', '도싯 크라이스트처치', '多塞特克赖斯特彻奇'), 'Worldwide remote': ('Weltweit remote', 'À distance dans le monde entier', 'Remoto desde cualquier país', 'Da remoto in tutto il mondo', 'Дистанційно з усього світу', '世界各地からリモート', '전 세계 원격', '全球远程'), 'Enfield, London': ('Enfield, London', 'Enfield, Londres', 'Enfield, Londres', 'Enfield, Londra', 'Енфілд, Лондон', 'ロンドン、エンフィールド', '런던 엔필드', '伦敦恩菲尔德'), 'London, exact venue TBC': ('London, genauer Ort noch offen', 'Londres, lieu précis à confirmer', 'Londres, lugar exacto por confirmar', 'Londra, sede esatta da confermare', 'Лондон, точне місце уточнюється', 'ロンドン、会場未定', '런던, 정확한 장소 미정', '伦敦，具体场地待定')})

BASIC_LOCATION.update({'Manchester / remote project work': ('Manchester / projektbezogen remote', 'Manchester / travail à distance par projet', 'Mánchester / trabajo remoto por proyecto', 'Manchester / lavoro a distanza per progetto', 'Манчестер / дистанційна проєктна робота', 'マンチェスター／プロジェクト単位のリモート勤務', '맨체스터 / 프로젝트 단위 원격 근무', '曼彻斯特／项目远程工作'), 'London rehearsals; UK, Ireland and Europe tour': ('Proben in London; Tournee durch das Vereinigte Königreich, Irland und Europa', 'Répétitions à Londres ; tournée au Royaume-Uni, en Irlande et en Europe', 'Ensayos en Londres; gira por Reino Unido, Irlanda y Europa', 'Prove a Londra; tournée nel Regno Unito, in Irlanda e in Europa', 'Репетиції в Лондоні; гастролі Великою Британією, Ірландією та Європою', 'ロンドンで稽古、英国・アイルランド・欧州巡演', '런던 리허설, 영국·아일랜드·유럽 순회공연', '伦敦排练；英国、爱尔兰及欧洲巡演'), 'London / remote': ('London / remote', 'Londres / à distance', 'Londres / remoto', 'Londra / da remoto', 'Лондон / дистанційно', 'ロンドン／リモート', '런던 / 원격', '伦敦／远程'), 'White City, London / hybrid': ('White City, London / hybrid', 'White City, Londres / hybride', 'White City, Londres / modalidad híbrida', 'White City, Londra / modalità ibrida', 'Вайт-Сіті, Лондон / гібридний формат', 'ロンドン、ホワイトシティ／ハイブリッド勤務', '런던 화이트시티 / 하이브리드 근무', '伦敦怀特城／混合办公'), 'Manchester': ('Manchester', 'Manchester', 'Mánchester', 'Manchester', 'Манчестер', 'マンチェスター', '맨체스터', '曼彻斯特'), 'Salford': ('Salford', 'Salford', 'Salford', 'Salford', 'Солфорд', 'サルフォード', '솔퍼드', '索尔福德'), 'Newcastle upon Tyne': ('Newcastle upon Tyne', 'Newcastle upon Tyne', 'Newcastle upon Tyne', 'Newcastle upon Tyne', 'Ньюкасл-апон-Тайн', 'ニューカッスル・アポン・タイン', '뉴캐슬어폰타인', '泰恩河畔纽卡斯尔'), 'Central London': ('London (Zentrum)', 'Centre de Londres', 'Centro de Londres', 'Centro di Londra', 'Центр Лондона', 'ロンドン中心部', '런던 중심부', '伦敦市中心'), 'Middleton': ('Middleton', 'Middleton', 'Middleton', 'Middleton', 'Міддлтон', 'ミドルトン', '미들턴', '米德尔顿'), 'Swansea': ('Swansea', 'Swansea', 'Swansea', 'Swansea', 'Свонсі', 'スウォンジー', '스완지', '斯旺西'), 'London Palladium': ('London Palladium', 'London Palladium', 'London Palladium', 'London Palladium', 'Лондонський Палладіум', 'ロンドン・パラディアム', '런던 팔라디움', '伦敦帕拉迪姆剧院'), 'UK touring; North West, London or South West base preferred': ('UK-Tournee; bevorzugt Nordwesten, London oder Südwesten', 'Tournée britannique ; base dans le Nord-Ouest, Londres ou le Sud-Ouest de préférence', 'Gira por Reino Unido; preferencia por residencia en el noroeste, Londres o suroeste', 'Tournée nel Regno Unito; preferenza per il Nord-Ovest, Londra o il Sud-Ovest', 'Гастролі Великою Британією; перевага базі на північному заході, у Лондоні або на південному заході', '英国ツアー、北西部・ロンドン・南西部を拠点とする方を優先', '영국 순회, 북서부·런던·남서부 거주자 우대', '英国巡演；优先考虑以西北部、伦敦或西南部为基地的演员'), 'Edinburgh': ('Edinburgh', 'Édimbourg', 'Edimburgo', 'Edimburgo', 'Единбург', 'エディンバラ', '에든버러', '爱丁堡'), 'London, likely Enfield': ('London, voraussichtlich Enfield', 'Londres, probablement Enfield', 'Londres, probablemente Enfield', 'Londra, probabilmente Enfield', 'Лондон, ймовірно Енфілд', 'ロンドン、エンフィールド予定', '런던, 엔필드 예상', '伦敦，预计恩菲尔德'), 'London, Marylebone Theatre and UK tours': ('London, Marylebone Theatre und UK-Tourneen', 'Londres, Marylebone Theatre et tournées britanniques', 'Londres, Marylebone Theatre y giras por Reino Unido', 'Londra, Marylebone Theatre e tournée nel Regno Unito', 'Лондон, Marylebone Theatre та гастролі Великою Британією', 'ロンドン、Marylebone Theatreおよび英国ツアー', '런던 Marylebone Theatre 및 영국 순회', '伦敦 Marylebone Theatre 及英国巡演'), 'Reading, Berkshire': ('Reading, Berkshire', 'Reading, Berkshire', 'Reading, Berkshire', 'Reading, Berkshire', 'Редінг, Беркшир', 'レディング、バークシャー', '레딩, 버크셔', '伯克郡雷丁'), 'Remote-style audio submissions; UK eligibility not stated': ('Audioeinsendungen aus der Ferne; UK-Zulassung nicht angegeben', 'Envoi audio à distance ; admissibilité depuis le Royaume-Uni non précisée', 'Envío de audio a distancia; elegibilidad desde Reino Unido no indicada', 'Invio audio a distanza; ammissibilità dal Regno Unito non indicata', 'Дистанційне надсилання аудіо; допуск із Великої Британії не зазначено', 'リモート音声提出、英国からの応募資格は未記載', '원격 음성 제출, 영국 지원 자격 미기재', '远程提交音频；未说明英国申请资格'), 'Online audition; recording location and UK eligibility not stated': ('Online-Vorsprechen; Aufnahmeort und UK-Zulassung nicht angegeben', 'Audition en ligne ; lieu d’enregistrement et admissibilité britannique non précisés', 'Audición en línea; ubicación de grabación y elegibilidad británica no indicadas', 'Audizione online; sede di registrazione e ammissibilità britannica non indicate', 'Онлайн-проби; місце запису й допуск із Великої Британії не зазначено', 'オンライン応募、収録場所と英国からの応募資格は未記載', '온라인 오디션, 녹음 장소 및 영국 지원 자격 미기재', '线上试音；未说明录音地点及英国申请资格'), 'Location to be confirmed': ('Ort noch offen', 'Lieu à confirmer', 'Ubicación pendiente de confirmar', 'Luogo da confermare', 'Місце уточнюється', '場所未定', '장소 미정', '地点待定')})

BASIC_LOCATION.update({'Ancoats, Manchester': ('Ancoats, Manchester', 'Ancoats, Manchester', 'Ancoats, Mánchester', 'Ancoats, Manchester', 'Анкоутс, Манчестер', 'アンコーツ、マンチェスター', '앤코츠, 맨체스터', '安科茨，曼彻斯特'), 'Bristol / Winchester': ('Bristol / Winchester', 'Bristol / Winchester', 'Bristol / Winchester', 'Bristol / Winchester', 'Бристоль / Вінчестер', 'ブリストル / ウィンチェスター', '브리스틀 / 윈체스터', '布里斯托尔 / 温彻斯特'), 'Remote; near Central European time': ('Remote; nahe mitteleuropäischer Zeit', 'À distance ; proche du fuseau d’Europe centrale', 'Remoto; cerca de la hora centroeuropea', 'Da remoto; vicino al fuso dell’Europa centrale', 'Дистанційно; поблизу центральноєвропейського часу', 'リモート、中央欧州時間に近い地域', '원격, 중부 유럽 시간대 근접', '远程；接近中欧时间'), 'Haslingden and Waterfoot, Lancashire': ('Haslingden und Waterfoot, Lancashire', 'Haslingden et Waterfoot, Lancashire', 'Haslingden y Waterfoot, Lancashire', 'Haslingden e Waterfoot, Lancashire', 'Гаслінгден і Вотерфут, Ланкашир', 'ランカシャー、ハスリングデンとウォーターフット', '랭커셔 해슬링던 및 워터풋', '兰开夏郡哈斯灵登和沃特富特'), 'Countesthorpe, Leicestershire': ('Countesthorpe, Leicestershire', 'Countesthorpe, Leicestershire', 'Countesthorpe, Leicestershire', 'Countesthorpe, Leicestershire', 'Каунтесторп, Лестершир', 'レスターシャー、カウンテスソープ', '레스터셔 카운테스토프', '莱斯特郡康特索普'), 'Chichester, West Sussex': ('Chichester, West Sussex', 'Chichester, Sussex de l’Ouest', 'Chichester, Sussex Occidental', 'Chichester, West Sussex', 'Чичестер, Західний Сассекс', 'ウェストサセックス、チチェスター', '웨스트서식스 치체스터', '西萨塞克斯郡奇切斯特'), 'Midlands / Edinburgh': ('Midlands / Edinburgh', 'Midlands / Édimbourg', 'Midlands / Edimburgo', 'Midlands / Edimburgo', 'Мідлендс / Единбург', 'ミッドランズ／エディンバラ', '미들랜즈 / 에든버러', '英格兰中部／爱丁堡'), 'London WC2H 8AF': ('London WC2H 8AF', 'Londres WC2H 8AF', 'Londres WC2H 8AF', 'Londra WC2H 8AF', 'Лондон WC2H 8AF', 'ロンドン WC2H 8AF', '런던 WC2H 8AF', '伦敦 WC2H 8AF')})

BASIC_LOCATION.update({'London and Brighton': ('London und Brighton', 'Londres et Brighton', 'Londres y Brighton', 'Londra e Brighton', 'Лондон і Брайтон', 'ロンドンおよびブライトン', '런던 및 브라이턴', '伦敦及布莱顿'), 'Solihull': ('Solihull', 'Solihull', 'Solihull', 'Solihull', 'Солігалл', 'ソリフル', '솔리헐', '索利赫尔'), 'Somerset, East Yorkshire and North Lincolnshire': ('Somerset, East Yorkshire und North Lincolnshire', 'Somerset, Yorkshire de l’Est et North Lincolnshire', 'Somerset, Yorkshire del Este y Lincolnshire del Norte', 'Somerset, Yorkshire orientale e Lincolnshire settentrionale', 'Сомерсет, Східний Йоркшир і Північний Лінкольншир', 'サマセット、イースト・ヨークシャー、ノース・リンカンシャー', '서머싯, 이스트요크셔, 노스링컨셔', '萨默塞特、东约克郡和北林肯郡'), 'Weymouth': ('Weymouth', 'Weymouth', 'Weymouth', 'Weymouth', 'Веймут', 'ウェイマス', '웨이머스', '韦茅斯'), 'Europe and Egypt': ('Europa und Ägypten', 'Europe et Égypte', 'Europa y Egipto', 'Europa ed Egitto', 'Європа та Єгипет', '欧州とエジプト', '유럽 및 이집트', '欧洲和埃及'), 'UK and EU routes': ('Routen im Vereinigten Königreich und der EU', 'Itinéraires au Royaume-Uni et dans l’UE', 'Rutas en Reino Unido y UE', 'Itinerari nel Regno Unito e nell’UE', 'Маршрути у Великій Британії та ЄС', '英国・EUのルート', '영국 및 EU 노선', '英国及欧盟路线'), 'Blackpool': ('Blackpool', 'Blackpool', 'Blackpool', 'Blackpool', 'Блекпул', 'ブラックプール', '블랙풀', '布莱克浦'), 'Online audition; recording location and UK eligibility not stated': ('Online-Vorsprechen; Aufnahmeort und UK-Zulassung nicht angegeben', 'Audition en ligne ; lieu d’enregistrement et admissibilité UK non précisés', 'Audición online; lugar de grabación y elegibilidad desde Reino Unido no indicados', 'Audizione online; luogo di registrazione e idoneità UK non indicati', 'Онлайн-прослуховування; місце запису й можливість участі з Великої Британії не вказані', 'オンライン審査、収録場所・英国からの応募資格は未記載', '온라인 오디션; 녹음 장소 및 영국 지원 자격 미기재', '线上试音；录音地点及英国申请资格未注明')})

BASIC_LOCATION.update({'Photo submission; shoot location not stated': ('Fotobewerbung; Drehort nicht genannt', 'Candidature photo ; lieu de tournage non précisé', 'Envío de fotos; lugar de rodaje no indicado', 'Candidatura con foto; luogo delle riprese non indicato', 'Подання фото; місце зйомки не вказано', '写真応募、撮影場所は未記載', '사진 지원, 촬영 장소 미기재', '照片申请；拍摄地点未注明'), 'London and surrounding areas': ('London und Umgebung', 'Londres et environs', 'Londres y alrededores', 'Londra e dintorni', 'Лондон і околиці', 'ロンドンと周辺地域', '런던 및 인근 지역', '伦敦及周边地区'), 'Worldwide remote': ('Weltweit remote', 'Télétravail dans le monde entier', 'Remoto desde cualquier país', 'Da remoto in tutto il mondo', 'Дистанційно з усього світу', '世界各地からリモート可', '전 세계 원격', '全球远程'), 'Swindon': ('Swindon', 'Swindon', 'Swindon', 'Swindon', 'Свіндон', 'スウィンドン', '스윈던', '斯温登'), 'Margate': ('Margate', 'Margate', 'Margate', 'Margate', 'Маргейт', 'マーゲート', '마게이트', '马盖特')})

BASIC_LOCATION.update({'Online audition; native US English required; UK eligibility not stated': ('Online-Vorsprechen; US-Englisch als Muttersprache; Eignung im Vereinigten Königreich nicht angegeben', 'Audition en ligne ; anglais américain langue maternelle requis ; éligibilité au Royaume-Uni non précisée', 'Audición en línea; inglés estadounidense nativo obligatorio; elegibilidad en Reino Unido no indicada', 'Provino online; inglese americano madrelingua obbligatorio; ammissibilità dal Regno Unito non indicata', 'Онлайн-прослуховування; американська англійська як рідна; участь із Великої Британії не уточнена', 'オンラインオーディション。米国英語ネイティブ必須。英国からの応募資格は記載なし', '온라인 오디션; 미국 영어 원어민 필수; 영국 지원 자격 미기재', '在线试音；要求美式英语母语者；未说明英国申请资格'), 'Rochdale': ('Rochdale', 'Rochdale', 'Rochdale', 'Rochdale', 'Рочдейл', 'ロッチデール', '로치데일', '罗奇代尔'), 'North East Scotland': ('Nordostschottland', 'Nord-est de l’Écosse', 'Noreste de Escocia', 'Scozia nord-orientale', 'Північний схід Шотландії', 'スコットランド北東部', '스코틀랜드 북동부', '苏格兰东北部'), 'Greater Manchester': ('Greater Manchester', 'Grand Manchester', 'Gran Mánchester', 'Greater Manchester', 'Великий Манчестер', 'グレーター・マンチェスター', '그레이터 맨체스터', '大曼彻斯特'), 'Argyll and Bute, Scotland': ('Argyll and Bute, Schottland', 'Argyll and Bute, Écosse', 'Argyll and Bute, Escocia', 'Argyll and Bute, Scozia', 'Аргайл і Б’ют, Шотландія', 'アーガイル・アンド・ビュート、スコットランド', '스코틀랜드 아가일 앤드 뷰트', '苏格兰阿盖尔-比特')})

BASIC_LOCATION.update({'Remote recording; UK eligibility not stated': ('Fernaufnahme; UK-Zulassung nicht angegeben', 'Enregistrement à distance ; admissibilité UK non précisée', 'Grabación remota; elegibilidad UK no indicada', 'Registrazione da remoto; idoneità UK non specificata', 'Дистанційний запис; допуск з Великої Британії не вказаний', '遠隔録音。英国からの応募資格は未記載', '원격 녹음, 영국 지원 자격 미기재', '远程录音；未说明英国申请资格'), 'Elstree': ('Elstree', 'Elstree', 'Elstree', 'Elstree', 'Елстрі', 'エルストリー', '엘스트리', '埃尔斯特里'), 'Enfield': ('Enfield', 'Enfield', 'Enfield', 'Enfield', 'Енфілд', 'エンフィールド', '엔필드', '恩菲尔德'), 'Liverpool': ('Liverpool', 'Liverpool', 'Liverpool', 'Liverpool', 'Ліверпуль', 'リバプール', '리버풀', '利物浦'), 'London (within M25)': ('London (innerhalb der M25)', 'Londres (à l’intérieur de la M25)', 'Londres (dentro de la M25)', 'Londra (all’interno della M25)', 'Лондон (у межах M25)', 'ロンドン（M25内）', '런던(M25 이내)', '伦敦（M25以内）'), 'Ellesmere Port': ('Ellesmere Port', 'Ellesmere Port', 'Ellesmere Port', 'Ellesmere Port', 'Елсмір-Порт', 'エルズミアポート', '엘즈미어포트', '埃尔斯米尔港'), 'Glasgow': ('Glasgow', 'Glasgow', 'Glasgow', 'Glasgow', 'Глазго', 'グラスゴー', '글래스고', '格拉斯哥'), 'London; The Cockpit': ('London; The Cockpit', 'Londres ; The Cockpit', 'Londres; The Cockpit', 'Londra; The Cockpit', 'Лондон; The Cockpit', 'ロンドン、The Cockpit', '런던; The Cockpit', '伦敦；The Cockpit'), 'Northampton; East Midlands': ('Northampton; East Midlands', 'Northampton ; Midlands de l’Est', 'Northampton; Midlands Orientales', 'Northampton; Midlands orientali', 'Нортгемптон; Східний Мідлендс', 'ノーサンプトン、イースト・ミッドランズ', '노샘프턴; 이스트미들랜즈', '北安普顿；东米德兰兹'), 'Scotland; Edinburgh presentation': ('Schottland; Präsentation in Edinburgh', 'Écosse ; présentation à Édimbourg', 'Escocia; presentación en Edimburgo', 'Scozia; presentazione a Edimburgo', 'Шотландія; презентація в Единбурзі', 'スコットランド、エディンバラで発表', '스코틀랜드; 에든버러 발표', '苏格兰；爱丁堡展示'), 'Scottish Borders; Edinburgh premiere': ('Scottish Borders; Premiere in Edinburgh', 'Scottish Borders ; première à Édimbourg', 'Scottish Borders; estreno en Edimburgo', 'Scottish Borders; prima a Edimburgo', 'Скоттіш-Бордерс; прем’єра в Единбурзі', 'スコティッシュ・ボーダーズ、エディンバラ初演', '스코티시보더스; 에든버러 초연', '苏格兰边区；爱丁堡首演')})

BASIC_LOCATION['Doniford Bay Holiday Park, Watchet, Somerset'] = ('Doniford Bay Holiday Park, Watchet, Somerset', 'Doniford Bay Holiday Park, Watchet, Somerset', 'Doniford Bay Holiday Park, Watchet, Somerset', 'Doniford Bay Holiday Park, Watchet, Somerset', 'Doniford Bay Holiday Park, Вотчет, Сомерсет', 'Doniford Bay Holiday Park、サマセット州ウォチェット', 'Doniford Bay Holiday Park, 서머싯 워쳇', 'Doniford Bay Holiday Park，萨默塞特郡沃切特')

LOCAL_JOIN=(" und "," et "," y "," e "," і ","・"," 및 ","和")
UK_TIME={"en":"UK","de":"brit. Zeit","fr":"heure du Royaume-Uni","es":"hora británica","it":"ora del Regno Unito","uk":"час Великої Британії","ja":"英国時間","ko":"영국 시간","zh-cn":"英国时间"}

BASIC_LOCATION.update({'Plymouth / South West / Edinburgh': ('Plymouth / Südwestengland / Edinburgh', 'Plymouth / Sud-Ouest / Édimbourg', 'Plymouth / suroeste de Inglaterra / Edimburgo', 'Plymouth / Inghilterra sud-occidentale / Edimburgo', 'Плімут / південний захід Англії / Единбург', 'プリマス／イングランド南西部／エディンバラ', '플리머스 / 잉글랜드 남서부 / 에든버러', '普利茅斯／英格兰西南部／爱丁堡'), 'Manchester, North West England': ('Manchester, Nordwestengland', 'Manchester, Nord-Ouest de l’Angleterre', 'Mánchester, noroeste de Inglaterra', 'Manchester, Inghilterra nord-occidentale', 'Манчестер, північний захід Англії', 'マンチェスター、イングランド北西部', '맨체스터, 잉글랜드 북서부', '曼彻斯特，英格兰西北部'), 'UK and international engagements': ('Engagements im Vereinigten Königreich und international', 'Engagements au Royaume-Uni et à l’international', 'Actuaciones en Reino Unido e internacionales', 'Ingaggi nel Regno Unito e internazionali', 'Виступи у Великій Британії та за кордоном', '英国および海外公演', '영국 및 국제 공연', '英国及国际演出'), 'International tour and corporate events': ('Internationale Tournee und Firmenveranstaltungen', 'Tournée internationale et événements d’entreprise', 'Gira internacional y eventos corporativos', 'Tour internazionale ed eventi aziendali', 'Міжнародні гастролі та корпоративні заходи', '国際ツアーおよび企業イベント', '국제 순회 및 기업 행사', '国际巡演及企业活动'), 'Remote worldwide': ('Weltweit remote', 'À distance dans le monde entier', 'Remoto mundial', 'Da remoto in tutto il mondo', 'Дистанційно по всьому світу', '世界各地からリモート', '전 세계 원격', '全球远程'), 'Sheffield': ('Sheffield', 'Sheffield', 'Sheffield', 'Sheffield', 'Шеффілд', 'シェフィールド', '셰필드', '谢菲尔德'), 'Cove Park, Argyll & Bute, Scotland': ('Cove Park, Argyll & Bute, Schottland', 'Cove Park, Argyll & Bute, Écosse', 'Cove Park, Argyll & Bute, Escocia', 'Cove Park, Argyll & Bute, Scozia', 'Коув-Парк, Аргайл і Б’ют, Шотландія', 'スコットランド、アーガイル・アンド・ビュートのCove Park', '스코틀랜드 아가일 앤드 뷰트 Cove Park', '苏格兰阿盖尔-比特 Cove Park'), 'Colchester, Essex': ('Colchester, Essex', 'Colchester, Essex', 'Colchester, Essex', 'Colchester, Essex', 'Колчестер, Ессекс', 'エセックス州コルチェスター', '에식스주 콜체스터', '埃塞克斯郡科尔切斯特')})

BASIC_LOCATION.update({'London (venue not yet announced)': ('London (Spielstätte noch offen)', 'Londres (salle pas encore annoncée)', 'Londres (recinto por anunciar)', 'Londra (teatro da annunciare)', 'Лондон (майданчик ще не оголошено)', 'ロンドン（会場未発表）', '런던(공연장 미공개)', '伦敦（场馆尚未公布）'), 'Blackpool, Wyre and Fylde': ('Blackpool, Wyre und Fylde', 'Blackpool, Wyre et Fylde', 'Blackpool, Wyre y Fylde', 'Blackpool, Wyre e Fylde', 'Блекпул, Вайр і Файлд', 'ブラックプール、ワイア、ファイルド', '블랙풀, 와이어 및 파일드', '布莱克浦、怀尔和法尔德'), 'Manchester (hybrid)': ('Manchester (hybrid)', 'Manchester (hybride)', 'Mánchester (híbrido)', 'Manchester (ibrido)', 'Манчестер (гібридно)', 'マンチェスター（ハイブリッド）', '맨체스터(하이브리드)', '曼彻斯特（混合办公）'), 'Leicester Forest East': ('Leicester Forest East', 'Leicester Forest East', 'Leicester Forest East', 'Leicester Forest East', 'Лестер-Форест-Іст', 'レスター・フォレスト・イースト', '레스터 포리스트 이스트', '莱斯特森林东区'), 'UK remote or hybrid (Wakefield)': ('UK-remote oder hybrid (Wakefield)', 'À distance au Royaume-Uni ou hybride (Wakefield)', 'Remoto en Reino Unido o híbrido (Wakefield)', 'Da remoto nel Regno Unito o ibrido (Wakefield)', 'Дистанційно у Великій Британії або гібридно (Вейкфілд)', '英国リモートまたはウェイクフィールドでハイブリッド', '영국 원격 또는 웨이크필드 하이브리드', '英国远程或韦克菲尔德混合办公'), 'Remote, English-language; UK eligibility not explicitly stated': ('Remote, englischsprachig; UK-Zulassung nicht ausdrücklich angegeben', 'À distance, en anglais ; admissibilité depuis le Royaume-Uni non précisée', 'Remoto, en inglés; elegibilidad desde Reino Unido no indicada', 'Da remoto, in inglese; idoneità dal Regno Unito non indicata', 'Дистанційно, англомовно; допуск із Великої Британії не уточнено', 'リモート・英語、英国からの応募資格は明記なし', '원격 영어 작업, 영국 지원 자격 미명시', '远程英语配音；未明确英国申请资格'), 'Online audition; recording delivery by file; UK eligibility not stated': ('Online-Vorsprechen; Aufnahmen per Datei; UK-Zulassung nicht angegeben', 'Audition en ligne, livraison des enregistrements par fichier ; admissibilité britannique non précisée', 'Audición en línea, envío de archivos; elegibilidad británica no indicada', 'Audizione online, consegna tramite file; idoneità britannica non indicata', 'Онлайн-проби, надсилання запису файлом; допуск із Великої Британії не вказано', 'オンライン応募・音声ファイル納品、英国からの応募資格未記載', '온라인 오디션 및 파일 납품, 영국 지원 자격 미기재', '在线试音、文件交付；未说明英国申请资格'), 'Lincolnshire, UK / Sibiu, Romania': ('Lincolnshire, UK / Sibiu, Rumänien', 'Lincolnshire, Royaume-Uni / Sibiu, Roumanie', 'Lincolnshire, Reino Unido / Sibiu, Rumanía', 'Lincolnshire, Regno Unito / Sibiu, Romania', 'Лінкольншир, Велика Британія / Сібіу, Румунія', '英国リンカンシャー／ルーマニア・シビウ', '영국 링컨셔 / 루마니아 시비우', '英国林肯郡／罗马尼亚锡比乌')})

BASIC_LOCATION.update({'Dorchester': ('Dorchester', 'Dorchester', 'Dorchester', 'Dorchester', 'Дорчестер', 'ドーチェスター', '도체스터', '多切斯特'), 'Somerset': ('Somerset', 'Somerset', 'Somerset', 'Somerset', 'Сомерсет', 'サマセット', '서머싯', '萨默塞特'), 'Belfast': ('Belfast', 'Belfast', 'Belfast', 'Belfast', 'Белфаст', 'ベルファスト', '벨파스트', '贝尔法斯特'), 'Beaconsfield': ('Beaconsfield', 'Beaconsfield', 'Beaconsfield', 'Beaconsfield', 'Біконсфілд', 'ビーコンズフィールド', '비컨즈필드', '比肯斯菲尔德'), 'Hastings, East Sussex': ('Hastings, East Sussex', 'Hastings, Sussex de l’Est', 'Hastings, Sussex Oriental', 'Hastings, East Sussex', 'Гастінгс, Східний Сассекс', 'イースト・サセックス州ヘイスティングス', '이스트서식스 헤이스팅스', '东萨塞克斯郡黑斯廷斯'), 'Online audition; UK eligibility not stated': ('Online-Vorsprechen; UK-Zulassung nicht angegeben', 'Audition en ligne ; admissibilité britannique non précisée', 'Audición en línea; elegibilidad británica no indicada', 'Provino online; ammissibilità dal Regno Unito non specificata', 'Онлайн-прослуховування; допуск із Великої Британії не вказаний', 'オンラインオーディション、英国からの応募資格は未記載', '온라인 오디션, 영국 지원 자격 미기재', '在线试音；未说明英国申请资格')})

def local_place(value, locale):
    if locale=="en":
        return value
    i=list(LOCAL)[1:].index(locale)
    if value in BASIC_LOCATION:
        return BASIC_LOCATION[value][i]
    if value.endswith(", London"):
        value=value[:-len("London")]+BASIC_LOCATION["London"][i]
    return value.replace(" and ",LOCAL_JOIN[i])

def esc(s):
    return html.escape(str(s), quote=True)

def clear(s):
    return html.unescape(re.sub(r'<[^>]+>','',s)).strip()

def valid_day(s):
    return isinstance(s,str) and bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}',s)) and dt.date.fromisoformat(s).isoformat()==s

def validate(x):
    if not KEY.fullmatch(x["id"]) or x["kind"] not in {"casting","job","participation"}:
        raise ValueError("Invalid card identity")
    if "added" in x and not valid_day(x["added"]):
        raise ValueError("Invalid posting date")
    if x["date"] is not None and not valid_day(x["date"]):
        raise ValueError("Invalid deadline")
    if x["time"] is not None and (not x["date"] or not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d',x["time"])):
        raise ValueError("Invalid deadline hour")
    u=urlsplit(x["url"])
    if u.scheme!="https" or not u.hostname or u.username or u.password:
        raise ValueError("Invalid application URL")
    for k in ("title","summary","organization","location"):
        if not isinstance(x[k],str) or not 1<=len(x[k])<=1000:
            raise ValueError("Missing card copy for "+x["id"])

def expire(x, checked):
    if "expiryOverride" in x:
        v=x["expiryOverride"]
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',v):
            raise ValueError("Invalid conservative cutoff")
        return v, "deadline"
    if not x["date"]:
        day=dt.date.fromisoformat(x.get("voice",{}).get("verifiedOn",checked))+dt.timedelta(days=31)
        t=dt.time()
        kind="editorial-review"
    else:
        day=dt.date.fromisoformat(x["date"])
        t=dt.time.fromisoformat(x["time"]) if x["time"] else dt.time()
        if not x["time"]: day+=dt.timedelta(days=1)
        kind="event" if x.get("event") else "deadline"
    return dt.datetime.combine(day,t,UK).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),kind

def date_label(iso, locale):
    d=dt.date.fromisoformat(iso)
    if locale=="en":
        n=d.day
        suf="th" if 11<=n%100<=13 else {1:"st",2:"nd",3:"rd"}.get(n%10,"th")
        return f"{n}{suf} {d.strftime('%B')} {d.year}"
    if locale=="ja" or locale=="zh-cn":return f"{d.year}年{d.month}月{d.day}日"
    if locale=="ko":return f"{d.year}년 {d.month}월 {d.day}일"
    if locale in {"de","uk"}:return d.strftime("%d.%m.%Y")
    return d.strftime("%d/%m/%Y")

def pay_label(x, locale):
    if x.get("voice"):
        from voice_jobs import localized_pay
        return localized_pay(x,locale)
    txt=x["summary"]
    m=MONEY.search(txt)
    labs=LOCAL[locale]
    key=x["id"]
    if key=="itv-utv-show-presenter-2027":return dict(zip(LOCAL, ('Competitive salary; amount not stated', 'Wettbewerbsfähiges Gehalt; Betrag offen', 'Salaire compétitif ; montant non précisé', 'Salario competitivo; importe no indicado', 'Stipendio competitivo; importo non indicato', 'Конкурентна зарплата; сума невказана', '競争力のある給与・金額未公表', '경쟁력 있는 급여·금액 미공개', '有竞争力的薪资；金额未公布')))[locale]
    if key=="nfts-documentary-co-head-2027":return dict(zip(LOCAL, ('Approx.', 'Ca.', 'Env.', 'Aprox.', 'Circa', 'Близько', '約', '약', '约')))[locale]+" £39,000 / "+labs[16]
    if key.startswith("somerset-isolation-room-"):return dict(zip(LOCAL,("Paid freelance; amount not confirmed","Bezahlte freie Mitarbeit; Betrag nicht bestätigt","Mission rémunérée ; montant non confirmé","Trabajo remunerado; importe no confirmado","Lavoro retribuito; importo non confermato","Оплачувана робота; суму не підтверджено","有償フリーランス・金額未確認","유급 프리랜서·금액 미확인","有偿自由职业；金额未确认")))[locale]
    if key.startswith("playful-bvsc-"):
        return "SOLT/Equity" if key in {"playful-bvsc-asm-book-cover-2027","playful-bvsc-dsm-2027","playful-bvsc-sm-2027"} else "SOLT/BECTU"
    if key.startswith("derry-operation-desperation-"): return "ITC/Equity/WGGB"
    if key=="emt-ptbo-poetry-theatre-commission-2027": return "£3,000"
    if key=="hbf-ptbo-spoken-word-residency-2027": return f"£350 / {labs[15]} + £675"
    if key=="so-festival-sibiu-exchange-2027": return {"en":"Performance fee, amount not stated","de":"Auftrittshonorar, Betrag offen","fr":"Cachet, montant non précisé","es":"Caché, importe sin indicar","it":"Compenso, importo non indicato","uk":"Гонорар, сума не вказана","ja":"出演料あり・金額未公表","ko":"공연료 있음·금액 미공개","zh-cn":"有演出费，金额未公布"}[locale]
    if key=="unlimited-immersive-arts-access-producer-2027": return f"£34,720 / {labs[16]} (pro rata)"
    if key=="yaa-freelance-drama-teacher-leicester-2027": return f"£25–£35 / {labs[13]}"
    if key=="without-walls-creative-programme-manager-2027": return {"en":"From","de":"Ab","fr":"Dès","es":"Desde","it":"Da","uk":"Від","ja":"下限","ko":"최소","zh-cn":"起薪"}[locale]+f" £32,000 / {labs[16]}"
    reviewed_pay = {'boomtown-junior-producer-outdoor-2027': {'en': 'From £11,000', 'de': 'Ab £11,000', 'fr': 'Dès £11,000', 'es': 'Desde £11,000', 'it': 'Da £11,000', 'uk': 'Від £11,000', 'ja': '£11,000から', 'ko': '£11,000부터', 'zh-cn': '£11,000起'}, 'boomtown-art-department-lead-2027': {'en': 'Paid day rate; amount unspecified', 'de': 'Bezahlter Tagessatz; Höhe offen', 'fr': 'Tarif journalier ; montant non précisé', 'es': 'Tarifa diaria; importe sin especificar', 'it': 'Tariffa giornaliera; importo non indicato', 'uk': 'Денна ставка; сума невідома', 'ja': '日当あり・金額未公表', 'ko': '유급 일당·금액 미공개', 'zh-cn': '有薪日薪；金额未公布'}, 'boomtown-event-coordinator-commercial-2027': {'en': '£28,000 / year (pro rata)', 'de': '£28,000 / Jahr (anteilig)', 'fr': '£28,000 / an (au prorata)', 'es': '£28,000 / año (prorrata)', 'it': '£28,000 / anno (pro rata)', 'uk': '£28,000 / рік (пропорційно)', 'ja': '£28,000 / 年（比例支給）', 'ko': '£28,000 / 년 (비례 지급)', 'zh-cn': '£28,000 / 年（按比例）'}, 'ephemeral-ensemble-early-career-artist-2027': {'en': '£600', 'de': '£600', 'fr': '£600', 'es': '£600', 'it': '£600', 'uk': '£600', 'ja': '£600', 'ko': '£600', 'zh-cn': '£600'}, 'chichester-fringe-commissioning-grant-2027': {'en': '£300', 'de': '£300', 'fr': '£300', 'es': '£300', 'it': '£300', 'uk': '£300', 'ja': '£300', 'ko': '£300', 'zh-cn': '£300'}, 'curve-pleasance-edinburgh-national-partnership-2027': {'en': '£2,000', 'de': '£2,000', 'fr': '£2,000', 'es': '£2,000', 'it': '£2,000', 'uk': '£2,000', 'ja': '£2,000', 'ko': '£2,000', 'zh-cn': '£2,000'}, 'countesthorpe-academy-theatre-technician-2027': {'en': '£11,170–£12,515 / year', 'de': '£11,170–£12,515 / Jahr', 'fr': '£11,170–£12,515 / an', 'es': '£11,170–£12,515 / año', 'it': '£11,170–£12,515 / anno', 'uk': '£11,170–£12,515 / рік', 'ja': '£11,170–£12,515 / 年', 'ko': '£11,170–£12,515 / 년', 'zh-cn': '£11,170–£12,515 / 年'}}
    reviewed_pay.update({'opera-holland-park-stage-managers-2027': {'en': '£650–£720 / week', 'de': '£650–£720 / Woche', 'fr': '£650–£720 / semaine', 'es': '£650–£720 / semana', 'it': '£650–£720 / settimana', 'uk': '£650–£720 / тиждень', 'ja': '£650–£720 / 週', 'ko': '£650–£720 / 주', 'zh-cn': '£650–£720 / 周'}, 'hd-general-management-love-and-other-terrors-csm-2027': {'en': '£800 / week', 'de': '£800 / Woche', 'fr': '£800 / semaine', 'es': '£800 / semana', 'it': '£800 / settimana', 'uk': '£800 / тиждень', 'ja': '£800 / 週', 'ko': '£800 / 주', 'zh-cn': '£800 / 周'}, 'production-lx-junior-technician-apprentice-2027': {'en': '£15,210 / year', 'de': '£15,210 / Jahr', 'fr': '£15,210 / an', 'es': '£15,210 / año', 'it': '£15,210 / anno', 'uk': '£15,210 / рік', 'ja': '£15,210 / 年', 'ko': '£15,210 / 년', 'zh-cn': '£15,210 / 年'}, 'blackpool-tower-dungeon-actors-2027': {'en': '£14 / hour', 'de': '£14 / Stunde', 'fr': '£14 / heure', 'es': '£14 / hora', 'it': '£14 / ora', 'uk': '£14 / год', 'ja': '£14 / 時', 'ko': '£14 / 시간', 'zh-cn': '£14 / 小时'}, 'haven-littlesea-animation-host-2027': {'en': '£12.71 / hour', 'de': '£12.71 / Stunde', 'fr': '£12.71 / heure', 'es': '£12.71 / hora', 'it': '£12.71 / ora', 'uk': '£12.71 / год', 'ja': '£12.71 / 時', 'ko': '£12.71 / 시간', 'zh-cn': '£12.71 / 小时'}, 'uve-manchester-commercial-barista': {'en': '£350 / day', 'de': '£350 / Tag', 'fr': '£350 / jour', 'es': '£350 / día', 'it': '£350 / giorno', 'uk': '£350 / день', 'ja': '£350 / 日', 'ko': '£350 / 일', 'zh-cn': '£350 / 天'}, 'circomedia-bristol-technician-2027': {'en': '£28,000 advertised', 'de': '£28,000 angegeben', 'fr': '28 000 £ annoncés', 'es': '28 000 £ anunciadas', 'it': '28.000 £ annunciati', 'uk': '£28,000 заявлено', 'ja': '提示額 £28,000', 'ko': '공고 £28,000', 'zh-cn': '公布 £28,000'}, 'sgs-college-theatre-productions-technician-2027': {'en': '£25,287 FTE', 'de': '£25,287 VZÄ', 'fr': '25 287 £ ETP', 'es': '25 287 £ jornada completa', 'it': '25.287 £ tempo pieno', 'uk': '£25,287 повна ставка', 'ja': '£25,287 フルタイム換算', 'ko': '£25,287 전일제 환산', 'zh-cn': '£25,287 全职当量'}, 'uve-liverpool-left-hand-calligraphy': {'en': 'PACT/Equity rates', 'de': 'PACT/Equity-Tarife', 'fr': 'Tarifs PACT/Equity', 'es': 'Tarifas PACT/Equity', 'it': 'Tariffe PACT/Equity', 'uk': 'Ставки PACT/Equity', 'ja': 'PACT/Equity規定料金', 'ko': 'PACT/Equity 요율', 'zh-cn': 'PACT/Equity费率'}, 'uve-manchester-hand-calligraphy': {'en': 'PACT/Equity rates', 'de': 'PACT/Equity-Tarife', 'fr': 'Tarifs PACT/Equity', 'es': 'Tarifas PACT/Equity', 'it': 'Tariffe PACT/Equity', 'uk': 'Ставки PACT/Equity', 'ja': 'PACT/Equity規定料金', 'ko': 'PACT/Equity 요율', 'zh-cn': 'PACT/Equity费率'}, 'uve-manchester-silver-service-waiter': {'en': 'PACT/Equity rates', 'de': 'PACT/Equity-Tarife', 'fr': 'Tarifs PACT/Equity', 'es': 'Tarifas PACT/Equity', 'it': 'Tariffe PACT/Equity', 'uk': 'Ставки PACT/Equity', 'ja': 'PACT/Equity規定料金', 'ko': 'PACT/Equity 요율', 'zh-cn': 'PACT/Equity费率'}, 'casting-collective-middle-east-film-2026': {'en': 'Paid industry rates', 'de': 'Branchenübliche Vergütung', 'fr': 'Rémunération du secteur', 'es': 'Tarifas del sector', 'it': 'Tariffe di settore', 'uk': 'Галузеві ставки', 'ja': '業界基準の報酬', 'ko': '업계 기준 보수', 'zh-cn': '行业标准报酬'}, 'tag-live-unity-holidays-cast-2027': {'en': 'Rate not published', 'de': 'Honorar nicht veröffentlicht', 'fr': 'Tarif non publié', 'es': 'Tarifa no publicada', 'it': 'Compenso non pubblicato', 'uk': 'Ставку не оприлюднено', 'ja': '報酬未公表', 'ko': '보수 미공개', 'zh-cn': '报酬未公布'}, 'tag-tui-river-cruise-host-2027': {'en': 'Rate not published', 'de': 'Honorar nicht veröffentlicht', 'fr': 'Tarif non publié', 'es': 'Tarifa no publicada', 'it': 'Compenso non pubblicato', 'uk': 'Ставку не оприлюднено', 'ja': '報酬未公表', 'ko': '보수 미공개', 'zh-cn': '报酬未公布'}, 'tag-holiday-villages-showteam-2027': {'en': 'Rate not published', 'de': 'Honorar nicht veröffentlicht', 'fr': 'Tarif non publié', 'es': 'Tarifa no publicada', 'it': 'Compenso non pubblicato', 'uk': 'Ставку не оприлюднено', 'ja': '報酬未公表', 'ko': '보수 미공개', 'zh-cn': '报酬未公布'}})
    reviewed_pay.update({'cc-london-age-18-30-music-biopic': {'en': 'Paid; rate not published', 'de': 'Bezahlt; Gage nicht veröffentlicht', 'fr': 'Rémunéré ; tarif non communiqué', 'es': 'Remunerado; tarifa no publicada', 'it': 'Retribuito; compenso non pubblicato', 'uk': 'Оплачувана робота; ставку не оприлюднено', 'ja': '有償・報酬未公表', 'ko': '유급·보수 미공개', 'zh-cn': '有偿；报酬未公布'}})
    if key=="summerhall-directors-showcase-2027": return "£840"
    if key=="summerhall-hbf-writing-residency-2027": return f"£350 / {labs[15]} + £1,100"
    if key=="talent-talks-body-double-46018": return "£175 + £275"
    if key=="citizens-theatre-swing-technician-2027": return "£30,488 (FTE)"
    if key=="west-end-in-schools-dance-leaders-2027": return f"£165 / {labs[14]} · £100"
    if key=="global-grooves-creative-careers-oldham-2027": return "£3,000"
    if key in {"plymouth-pleasance-edinburgh-national-partnership-2027","turn-manchester-2027-call"}:
        amount={"plymouth-pleasance-edinburgh-national-partnership-2027":"£1,500 + £500","turn-manchester-2027-call":"£300"}[key]
        prefix={"en":"Up to","de":"Bis zu","fr":"Jusqu’à","es":"Hasta","it":"Fino a","uk":"До","ja":"上限","ko":"최대","zh-cn":"最高"}[locale]
        return prefix+" "+amount
    if key=="byre-st-andrews-playwriting-award-2027": return "£8,610"
    if key=="magnetic-north-space-time-2027": return "£648"
    if key in {"eiff-industry-manager-2027","eiff-guest-services-manager-2027","sheffield-docfest-film-programme-assistant-2027","sheffield-docfest-guest-services-manager-2027","sheffield-docfest-communications-coordinator-2027"}:
        amount={"eiff-industry-manager-2027":"£35,000","eiff-guest-services-manager-2027":"£35,000","sheffield-docfest-film-programme-assistant-2027":"£25,760","sheffield-docfest-guest-services-manager-2027":"£29,000","sheffield-docfest-communications-coordinator-2027":"£27,400"}[key]
        pro={"en":"pro rata","de":"anteilig","fr":"au prorata","es":"proporcional","it":"pro rata","uk":"пропорційно","ja":"按分","ko":"비례 지급","zh-cn":"按比例"}[locale]
        return amount+" ("+pro+")"
    if key in reviewed_pay: return reviewed_pay[key][locale]
    if key in {"death-note-barbican-head-sound-2027","death-note-barbican-head-wham-2027","death-note-barbican-head-video-2027"}:
        return "£50,000+"
    if key=="rainers-ghost-two-roles":return "£150–£300"
    if key=="octane-blackhaven-sound-designer-2027": return "US$600"
    if key=="pleasance-charlie-hartill-ensemble-2027": return {"en":"Up to","de":"Bis zu","fr":"Jusqu’à","es":"Hasta","it":"Fino a","uk":"До","ja":"上限","ko":"최대","zh-cn":"最高"}[locale]+" £10,000"
    if key=="pleasance-charlie-hartill-global-majority-2027": return "£10,000"
    if key=="west-end-in-schools-drama-facilitators-2027": return f"£165 / {labs[14]}"
    if key=="rainbow-productions-freelance-mould-casting-maker":return { "en":"Rate not confirmed","de":"Honorar offen","fr":"Tarif non confirmé","es":"Tarifa sin confirmar","it":"Compenso non confermato","uk":"Ставку не підтверджено","ja":"報酬未確定","ko":"보수 미확정","zh-cn":"报酬未确认"}[locale]
    if key=="leeds-festival-chorus-accompanist-2027":
        return f"{ {'en':'Expected from','de':'Voraussichtlich ab','fr':'Estimé dès','es':'Previsto desde','it':'Previsto da','uk':'Очікується від','ja':'想定下限','ko':'예상 하한','zh-cn':'预计起薪'}[locale]} £50 / {labs[13]}"
    if key=="milo-chip-spawnpoint-2026-12-28":
        return f"AU$70–130 / {labs[13]}"
    if key=="woodhouse-drama-comedy-2027-03-01":
        return "£500–£2,500"
    if key=="enb-employee-experience-lead":
        prefix={"en":"From","de":"Ab","fr":"Dès","es":"Desde","it":"Da","uk":"Від","ja":"下限","ko":"최소","zh-cn":"起薪"}[locale]
        return f"{prefix} £50,000 / {labs[16]}"
    if key=="liminal-space-creative-production-coordinator":
        return f"£28,000–£32,000 / {labs[16]} (FTE)"
    if key=="sandpit-theatre-technician-20261223":
        return f"£9,800–£10,600 / {labs[16]}"
    if key=="production-garden-freelance-crew-pool-20261223":
        return {"en":"Pool; fee unconfirmed","de":"Pool; Honorar offen","fr":"Vivier ; tarif non confirmé","es":"Bolsa; tarifa sin confirmar","it":"Elenco; tariffa non confermata","uk":"База; ставка невідома","ja":"人材登録・報酬未確定","ko":"인력풀·요율 미확정","zh-cn":"人才库；报酬未确认"}[locale]
    if key in {"pearson-virgin-comedy-2027","pearson-virgin-singers-2027","pearson-virgin-dancers-2027"}:
        pay={"pearson-virgin-comedy-2027":"US$1,200+","pearson-virgin-singers-2027":"US$1,100–1,500","pearson-virgin-dancers-2027":"US$1,000"}[key]
        return f"{pay} / {labs[15]}"
    if key in {"popinjay-stage-lx-2027","john-proctor-dresser-2027"}:
        return "SOLT/BECTU"
    if key in {"barbican-open-lab-2027","lion-unicorn-here4-2027"}:
        return m[0] if m else labs[11]
    if key=="phantom-peak-townsperson-2027": return f"£15.62 / {labs[13]}"
    if key=="bymouth-wild-duck-voice-cast-2027": return "US$350–US$1,800"
    if key=="smile-theatre-italy-school-tour-2027": return "€3,500 + €300"
    if key=="the-place-choreodrome-2027":return "£2,000 / £4,000"
    if key=="hidden-door-theatre-creative-lab-2027":
        return {"en":"Proposed","de":"Vorgeschlagen","fr":"Proposé","es":"Propuesto","it":"Proposto","uk":"Запропоновано","ja":"予定","ko":"제안 금액","zh-cn":"拟议"}[locale]+" £100"
    if key in {"dreamarts-rep-associate-artist-assistant-producer-2027","dreamarts-city-lions-creative-programme-producer-2027","dreamarts-expand-project-producer-2027","factory-international-audience-development-officer-2027"}:
        return m[0]+" / "+labs[16]+" (pro rata)"
    if key=="dlecter-night-at-movies-2027":
        return {"en":"Minimum","de":"Mindestens","fr":"Minimum","es":"Mínimo","it":"Minimo","uk":"Щонайменше","ja":"最低","ko":"최소","zh-cn":"最低"}[locale]+" £50"
    if key=="talent-talks-soft-drink-family-45859":return f"£350 / {labs[14]}"
    if key=="company-she-crown-understudy-2027":return f"£150 / {labs[14]}; £645 / {labs[15]}; £170"
    if key in TERMS: return TERMS[key]
    if key in HUB_ONLY:return {"en":"See each role","de":"Je nach Stelle","fr":"Selon le poste","es":"Según el puesto","it":"Secondo il ruolo","uk":"Залежить від посади","ja":"職種による","ko":"직무별 상이","zh-cn":"因岗位而异"}[locale]
    if x["kind"]=="participation" and key not in MISC_MONEY:
        if key=="south-devon-hamlet-profit-share":
            return {"en":"Profit share","de":"Erlösbeteiligung","fr":"Partage des recettes","es":"Reparto de ingresos","it":"Quota degli incassi","uk":"Частка виручки","ja":"収益分配","ko":"수익 배분","zh-cn":"收益分成"}[locale]
        if re.search(r'\bunpaid\b|volunteer|not paid',txt,re.I):
            return {"en":"Unpaid / voluntary","de":"Unbezahlt / ehrenamtlich","fr":"Non rémunéré / bénévole","es":"Sin remuneración / voluntariado","it":"Non retribuito / volontariato","uk":"Без оплати / волонтерство","ja":"無報酬・ボランティア","ko":"무급·자원봉사","zh-cn":"无薪／志愿参与"}[locale]
        return labs[11] if "free" not in txt.lower() else {"en":"Free to take part","de":"Kostenlose Teilnahme","fr":"Participation gratuite","es":"Participación gratuita","it":"Partecipazione gratuita","uk":"Безплатна участь","ja":"参加無料","ko":"무료 참여","zh-cn":"免费参加"}[locale]
    if key=="handlebards-romeo-juliet-2027": return f"£572–£600 / {labs[15]}"
    if not m: return labs[10]
    suffix=txt[m.end():].lower()
    unit=next((lab for p,lab in [(r"^\s*(?:an?|per) hour",labs[13]),(r"^\s*(?:an?|per) day",labs[14]),(r"^\s*(?:an?|per) week",labs[15]),(r"^\s*(?:an?|per) year",labs[16])] if re.search(p,suffix)), "")
    if key in YEAR:unit=labs[16]
    value=m[0]+(" / "+unit if unit else "")
    if key in FTE: value+=" (FTE)"
    if key in {"solomon-skin-deep","screen-yorkshire-project-manager","burnley-college-theatre-production-operations-technician"}:value={"en":"Up to","de":"Bis zu","fr":"Jusqu’à","es":"Hasta","it":"Fino a","uk":"До","ja":"上限","ko":"최대","zh-cn":"最高"}[locale]+" "+value
    if key in {"acting-film-collective-intake","neath-little-theatre-members","echo-youth-theatre-newsies"}:
        value={"en":"Participation cost","de":"Teilnahmegebühr","fr":"Frais de participation","es":"Coste de participación","it":"Costo di partecipazione","uk":"Вартість участі","ja":"参加費","ko":"참가비","zh-cn":"参与费用"}[locale]+": "+value
    return value

def render_card(x, locale, translations, copy, checked, original=None):
    labels=LOCAL[locale]
    expiry, expiry_kind=expire(x,checked)
    date=x["date"]
    if date:
        kind=labels[8] if x.get("event") else labels[7]
        hour=f' · {x["time"]} {UK_TIME[locale]}' if x["time"] else ""
        deadline=f'{esc(kind)}: <time datetime="{esc(date)}">{esc(date_label(date,locale)+hour)}</time>'
    else: deadline=esc(labels[9])
    mh=HEADING.search(original) if original else None
    if mh: title=clear(mh.group(1))
    elif locale=="en": title=x["title"]
    else: title=translations.get(x["id"])
    if not title:
        raise ValueError(f"Missing reviewed title: {locale} {x['id']}")
    
    loc=local_place(x["location"],locale)
    from voice_jobs import localized_org
    organization=localized_org(x,locale) if x.get("voice") else x["organization"]
    original_body=original
    if mh:
        # Keep existing photographs, translated text and all linked material. Preserve the
        # editorial title link as a secondary link rather than nesting it in the control.
        old_heading=mh.group(1)
        tail=f'<p>{old_heading}</p>' if "<a " in old_heading else ""
        original_body=original[:mh.start()]+original[mh.end():]+tail
    button_label=labels[6] if x["kind"]=="participation" else labels[5]
    button=f'<p><a class="opportunity-apply" href="{esc(x["url"])}" target="_blank" rel="noopener noreferrer">{esc(button_label)}</a></p>'
    if original_body:
        details=original_body
        # Put the existing verified application route in button position without discarding media or contextual links.
        applications=re.compile(r'<p>\s*<a\b([^>]*href="https://[^"]+"[^>]*)>([^<]*)</a>\s*</p>')
        found=list(applications.finditer(details))
        if found:
            target=found[-1]
            attrs=target.group(1)
            styled=f'<p><a class="opportunity-apply"{attrs}>{esc(button_label)}</a></p>'
            details=details[:target.start()]+styled+details[target.end():]
        else:details+=button
        # Retain source-critical details on editorial-derived cards.
        if x["id"]=="talent-talks-biscuit-host-45954":
            source_summary=x["summary"] if locale=="en" else copy.get(x["id"])
            if not source_summary:
                raise ValueError(f"Missing reviewed source details: {locale} {x['id']}")
            details+=f'<p class="opportunity-source-detail">{esc(source_summary)}</p>'
            if date and 'class="opportunity-added"' not in details:
                added=x.get("added",checked)
                details+=f'<p class="opportunity-added">{esc(ADDED[locale])}: <time datetime="{added}">{esc(date_label(added,locale))}</time></p>'
        elif x["id"]=="camden-stages-of-change-producer":
            caution={
                "en":"The employer’s midnight wording is ambiguous; apply early.",
                "de":"Die Formulierung des Arbeitgebers zu Mitternacht ist mehrdeutig; bewerben Sie sich frühzeitig.",
                "fr":"La formulation de l’employeur concernant minuit est ambiguë ; postulez suffisamment tôt.",
                "es":"La referencia del empleador a medianoche es ambigua; presenta tu solicitud con antelación.",
                "it":"La formulazione del datore di lavoro relativa alla mezzanotte è ambigua; candidati in anticipo.",
                "uk":"Формулювання роботодавця щодо опівночі неоднозначне; подавайте заявку завчасно.",
                "ja":"募集元の「午前0時」という記載は曖昧なため、早めの応募を推奨します。",
                "ko":"고용주의 자정 표기가 모호하므로 일찍 지원하는 것이 좋습니다.",
                "zh-cn":"招聘方对午夜截止时间的表述不明确，建议尽早申请。"
            }[locale]
            details+=f'<p class="opportunity-source-detail">{esc(caution)}</p>'
    else:
        summary=x["summary"] if locale=="en" else copy.get(x["id"])
        if not summary:
            raise ValueError(f"Missing reviewed details: {locale} {x['id']}")
        details=f'<p>{esc(loc)}</p><p>{esc(summary)}</p>{button}'
        added=x.get("added",checked)
        if date:details+=f'<p class="opportunity-added">{esc(ADDED[locale])}: <time datetime="{added}">{esc(date_label(added,locale))}</time></p>'
    # An expiryOverride may be an internal review date or a filming-date cutoff.
    # Only an explicitly advertised application deadline is eligible for urgency.
    closing = ' data-job-closing="true"' if x["kind"] == "casting" and date and not x.get("event") and "expiryOverride" not in x else ""
    return (f'<article class="tile opportunity-card" id="{esc(x["id"])}" data-job-expires="{expiry}" data-job-expiry-kind="{expiry_kind}" data-job-kind="{esc(x["kind"])}"{closing}>'
            '<details class="opportunity-details"><summary>'
            f'<span class="opportunity-head"><strong>{esc(title)}</strong><span> · {esc(organization)}</span></span>'
            f'<span class="opportunity-meta">{esc(pay_label(x,locale))} <span aria-hidden="true">·</span> {deadline}</span>'
            f'</summary><div class="opportunity-body">{details}</div></details></article>')

def transform(s, data, locale, pack, copy, now):
    if 'data-opportunities-rendered="true"' in s:raise ValueError("Jobs overlay was applied twice")
    by_id={x["id"]:x for x in data["records"]}
    wrapped=set()
    def replace(m):
        attr,body=m.groups()
        idm=re.search(r'\bid="([^"]+)"',attr)
        key=idm.group(1) if idm else ""
        if not key:
            key=next((k for k,v in CAST_STORIES.items() if v in body),"")
        if key not in by_id:return m[0]
        if key in wrapped:raise ValueError("Duplicate existing Jobs card: "+key)
        wrapped.add(key)
        return render_card(by_id[key],locale,pack,copy,data["checked"],body)
    s=CARD.sub(replace,s)
    sections=list(re.finditer(r'<section\b[^>]*>.*?</section>',s,re.S))
    if len(sections)!=4 or 'id="productions-to-watch"' not in sections[2][0] or 'id="industry-jobs"' not in sections[3][0]:
        raise ValueError("Unexpected public Jobs layout")
    hero,cast,watch,jobs=sections
    pending={}
    for kind in ("casting","job","participation"):
        rows=[x for x in data["records"] if x["kind"]==kind and x["id"] not in wrapped and not x.get("existingOnly") and expire(x,data["checked"])[0]>now]
        pending[kind]=[render_card(x,locale,pack,copy,data["checked"]) for x in rows]
    def sort_key(card):
        close=re.search(r'data-job-expires="([^"]+)"',card)
        return close[1] if close else "9999"
    def cards(original, kind):
        existing=[]
        for card in CARD.finditer(original):
            item=card[0]
            if 'data-job-kind=' not in card[1]:
                item=card[1][:-1]+f' data-job-kind="{kind}">'+card[2]+"</article>"
            existing.append(item)
        return sorted(existing+pending[kind],key=sort_key)
    def grid(items):
        return '<div class="links-grid opportunity-grid">'+''.join(items)+'</div>'
    def paragraph_section(id, title, intro, items):
        return f'<section class="section" id="{id}" aria-labelledby="{id}-title"><h2 id="{id}-title">{esc(title)}</h2>{intro}{grid(items)}</section>'
    labels=LOCAL[locale]
    board_title,offstage,empty={
      "en":("All open paid opportunities","Offstage jobs","No active listings match this filter."),
      "de":("Alle offenen bezahlten Angebote","Stellen hinter der Bühne","Keine offenen Angebote passen zum Filter."),
      "fr":("Toutes les offres rémunérées ouvertes","Emplois en coulisses","Aucune offre ouverte ne correspond à ce filtre."),
      "es":("Todas las oportunidades remuneradas abiertas","Puestos entre bastidores","No hay ofertas abiertas que coincidan con este filtro."),
      "it":("Tutte le opportunità retribuite aperte","Lavori dietro le quinte","Nessuna offerta aperta corrisponde al filtro."),
      "uk":("Усі відкриті оплачувані пропозиції","Робота за лаштунками","Немає відкритих пропозицій за цим фільтром."),
      "ja":("募集中の有給案件一覧","舞台裏の求人","該当する募集中の案件はありません。"),
      "ko":("현재 지원 가능한 유급 기회","무대 뒤 채용","조건에 맞는 모집이 없습니다."),
      "zh-cn":("全部开放的有薪机会","幕后岗位","没有符合筛选条件的开放岗位。"),
    }[locale]
    count_separator = "：" if locale in {"ja", "zh-cn"} else "&thinsp;:&nbsp;" if locale == "fr" else ":&nbsp;"
    aliases=''.join(f'<span id="{id}" class="opportunity-anchor"></span>' for id in ("current-auditions","industry-jobs","additional-casting","additional-paid-jobs"))
    filters='<div class="opportunity-filters" data-job-filters hidden role="group" aria-label="'+esc(labels[1])+'">'
    urgent={
      "en":"Casting closing within 48 hours",
      "de":"Castings mit Frist in den nächsten 48 Stunden",
      "fr":"Auditions : clôture sous 48 h",
      "es":"Audiciones que cierran en 48 horas",
      "it":"Audizioni in scadenza entro 48 ore",
      "uk":"Кастинги, що закриваються протягом 48 годин",
      "ja":"48時間以内に締め切るオーディション",
      "ko":"48시간 이내 마감 오디션",
      "zh-cn":"48小时内截止的试镜",
    }[locale]
    for kind,label in (("paid",board_title),("casting",labels[0]),("job",offstage),("closing48",urgent)):
        filters+=f'<button type="button" data-job-filter="{kind}" aria-pressed="{str(kind=="paid").lower()}" aria-controls="paid-opportunity-grid">{esc(label)}{count_separator}<span data-job-count-for="{kind}"></span></button>'
    filters+='</div>'
    cast_text=CARD.sub('',cast[0])
    cast_text=re.sub(r'<div class="links-grid">\s*</div>', '',cast_text)
    cast_heading=re.search(r'</h2>(.*?)</section>',cast_text,re.S)
    extras=cast_heading[1] if cast_heading else ""
    extras=re.sub(r'<p>\s*<a\b[^>]*href="#(?:productions-to-watch|industry-jobs)"[^>]*>.*?</a>\s*</p>', '', extras, flags=re.S)
    paid=sorted(cards(cast[0],"casting")+cards(jobs[0],"job"),key=sort_key)
    board=(f'<section class="section" id="paid-opportunities" aria-labelledby="paid-opportunities-title" data-opportunities-rendered="true">'
           f'{aliases}<h2 id="paid-opportunities-title">{esc(board_title)}{count_separator}<span class="opportunity-total" data-job-count-for="paid"></span></h2>'
           f'{filters}<p id="paid-filter-empty" hidden>{esc(empty)}</p>'
           +grid(paid).replace('class="links-grid opportunity-grid"','class="links-grid opportunity-grid" id="paid-opportunity-grid"',1)
           +extras+'</section>')
    join=paragraph_section("join-a-company",labels[2],f'<p>{esc(labels[4])}</p>',cards("","participation"))
    s=s[:hero.end()]+board+join+watch[0]+s[jobs.end():]
    return s.replace("</head>",'<link rel="stylesheet" href="/assets/opportunities.css"></head>',1)

def render_edition(source, data, locale, pack, copy, now):
    # Fail closed on malformed English/translated boards, but not on the explicitly
    # generated noindex availability notices for translations awaiting review.
    tag = re.search(r'<html\b[^>]*>', source)
    if locale != "en" and tag and 'data-au-jobs-unavailable="true"' in tag[0]:
        return None
    try:
        return transform(source, data, locale, pack, copy, now)
    except ValueError as exc:
        raise ValueError(f"Jobs edition {locale}: {exc}") from exc

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source",type=Path,required=True);ap.add_argument("--site",type=Path,required=True)
    ap.add_argument("--now",help="UTC reference time for testing (YYYY-MM-DDTHH:MM:SSZ)")
    a=ap.parse_args()
    now=a.now or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    data=json.loads((a.source/"content/jobs/opportunity-batch.json").read_text())
    packs=json.loads((a.source/"content/jobs/opportunity-titles.json").read_text())
    summaries=json.loads((a.source/"content/jobs/opportunity-copy.json").read_text())
    if not valid_day(data["checked"]):raise ValueError("Invalid coverage date")
    rows=data["records"]
    from voice_jobs import validate_voice, render_site as render_voice_site
    for x in rows:
        validate(x)
        validate_voice(x,valid_day)
    if len({x["id"] for x in rows})!=len(rows):raise ValueError("Duplicate editorial identity")
    (a.site/"assets").mkdir(exist_ok=True)
    (a.site/"assets/opportunities.css").write_bytes((a.source/"assets/opportunities.css").read_bytes())
    built=[]
    for locale in LOCAL:
        p=a.site/("" if locale=="en" else locale)/"casting-opportunities/index.html"
        if not p.is_file():
            if locale=="en":raise ValueError("No English Jobs output")
            continue
        page=render_edition(p.read_text(),data,locale,packs.get(locale,{}),summaries.get(locale,{}),now)
        if page is None:
            print(f"Jobs edition {locale} held: reviewed translation unavailable")
            continue
        p.write_text(page)
        built.append(locale)
    print(f"Rendered {len(rows)} opportunities on {len(built)} Jobs editions")
    render_voice_site(a.site,data,packs,summaries,now,expire,date_label,local_place,UK_TIME)
    from voice_agencies import render_site as render_agencies
    agency_data=json.loads((a.source/"content/voice/agency-directory.json").read_text(encoding="utf-8"))
    render_agencies(a.site,agency_data,date_label)

if __name__=="__main__":main()
