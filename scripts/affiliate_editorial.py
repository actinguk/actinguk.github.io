"""Build independent multilingual affiliate editorial guides, preserving the existing site."""
import argparse, json, re, hashlib
from pathlib import Path
from html import escape
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from voice_sitemap import BASE, LANGS, Page, filename, prefix, NS, XHTML

LABELS={
"":("Home","Career guides","Voice acting jobs","Language","Acting UK / Career guides","Related reading","Advertising","We earn a commission on eligible purchases made through this advertising link. Buying is optional and never affects access to jobs or auditions.","Open merchant website","Source"),
"de":("Startseite","Karriereratgeber","Voiceover-Jobs","Sprache","Acting UK / Karriere","Weiterlesen","Werbung","Für berechtigte Käufe über diesen Werbelink erhalten wir eine Provision. Ein Kauf ist freiwillig und hat keinen Einfluss auf den Zugang zu Jobs oder Castings.","Anbieter öffnen","Quelle"),
"fr":("Accueil","Guides de carrière","Emplois de voix off","Langue","Acting UK / Carrière","À lire aussi","Publicité","Nous recevons une commission sur les achats éligibles via ce lien publicitaire. L’achat est facultatif et n’a aucune incidence sur l’accès aux emplois ou aux auditions.","Voir le site marchand","Source"),
"es":("Inicio","Guías profesionales","Trabajos de voz","Idioma","Acting UK / Guías profesionales","Lecturas relacionadas","Publicidad","Recibimos una comisión por las compras válidas realizadas a través de este enlace publicitario. Comprar es opcional y nunca afecta al acceso a empleos o audiciones.","Visitar la tienda","Fuente"),
"it":("Home","Guide professionali","Lavori di voce","Lingua","Acting UK / Carriera","Letture correlate","Pubblicità","Riceviamo una commissione sugli acquisti idonei effettuati tramite questo link pubblicitario. L’acquisto è facoltativo e non influisce sull’accesso a lavori o provini.","Visita il sito del venditore","Fonte"),
"uk":("Головна","Кар’єрні посібники","Робота з голосом","Мова","Acting UK / Кар’єра","Читайте також","Реклама","Ми отримуємо комісію за покупки, що відповідають умовам, через це рекламне посилання. Купувати необов’язково, це не впливає на доступ до вакансій чи прослуховувань.","Відкрити сайт продавця","Джерело"),
"ja":("ホーム","キャリアガイド","声優の仕事","言語","Acting UK / キャリア","関連記事","広告","この広告リンクから対象となる購入があった場合、当サイトは紹介料を受け取ります。購入は任意で、求人やオーディションの利用には影響しません。","販売元のサイトを開く","出典"),
"ko":("홈","커리어 가이드","성우 일자리","언어","Acting UK / 커리어","관련 글","광고","이 광고 링크를 통한 적격 구매 시 수수료를 받습니다. 구매는 선택 사항이며 일자리나 오디션에 접근하는 데 영향을 주지 않습니다.","판매처 사이트 열기","출처"),
"zh-cn":("首页","职业指南","配音工作","语言","Acting UK / 职业指南","相关阅读","广告","通过此广告链接完成符合条件的购买时，我们会获得佣金。购买完全自愿，不影响获取招聘信息或参加试镜。","打开商家网站","来源"),
}
PRIVACY={"":"Privacy","de":"Datenschutz","fr":"Confidentialité","es":"Privacidad","it":"Privacy","uk":"Конфіденційність","ja":"プライバシー","ko":"개인정보 보호","zh-cn":"隐私"}
LANG_NAMES={"":"English","de":"Deutsch","fr":"Français","es":"Español","it":"Italiano","uk":"Українська","ja":"日本語","ko":"한국어","zh-cn":"简体中文"}
ALLOWED_HOSTS={"www.anrdoezrs.net","www.dpbolvw.net","www.kqzyfj.com","www.jdoqocy.com","www.tkqlhce.com","www.awltovhc.com"}
MARKER="data-actinguk-cj-guide"
def esc(x): return escape(str(x),quote=True)
def safe_text(value):
    if not isinstance(value,str) or not value.strip():raise ValueError("Missing editorial text")
    return value.strip()
def url_ok(url):
    p=urlsplit(url)
    return p.scheme=="https" and p.hostname and not p.username and not p.password and not re.search(r"\s",url)
def doc(row,locale):return row if locale=="" else row["locales"][locale]
def route(row):return "/guides/"+row["slug"]+".html"
def validate(data):
    rows=data["records"]; offers=data.get("offers",[])
    assert len(rows)==3
    slugs=set()
    for row in rows:
        assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",row["slug"]) and row["slug"] not in slugs
        slugs.add(row["slug"])
        assert row["kind"] in ("selftape","audition","voice")
        assert set(row["locales"])==set(LANGS)-{""}
        for locale in LANGS:
            d=doc(row,locale); safe_text(d["title"]);safe_text(d["description"])
            assert len(d["sections"])>=3
            for s in d["sections"]:
                safe_text(s["heading"])
                assert s["paragraphs"] and all(safe_text(p) for p in s["paragraphs"])
        assert len(row["sources"])>=2
        for s in row["sources"]: assert url_ok(s["url"]) and safe_text(s["support"])
    assert {r["kind"] for r in rows}=={"selftape","audition","voice"}
    seen=set()
    for o in offers:
        assert o["slug"] in slugs and o["status"] in ("pending","active")
        if o["status"]!="active": continue
        assert o["locale"] in LANGS and re.fullmatch(r"[a-z0-9-]+",o["advertiser"])
        assert re.fullmatch(r"[a-z0-9-]+",o["placement"])
        assert re.fullmatch(r"[A-Z]{2}|GLOBAL",o["market"])
        assert safe_text(o["label"]) and safe_text(o["marketLabel"]) and safe_text(o["approvalEvidence"])
        u=urlsplit(o["href"])
        assert url_ok(o["href"]) and u.hostname in ALLOWED_HOSTS and re.fullmatch(r"/click-[0-9]+-[0-9]+",u.path) and not u.fragment and not u.query
        # Country-specific offers remain inactive pending explicit eligible buyer country UI.
        assert o["market"]=="GLOBAL"
        key=(o["slug"],o["locale"],o["advertiser"],o["placement"],o["market"])
        assert key not in seen
        seen.add(key)
    return rows,offers
def links(row, locale, offers):
    lab=LABELS[locale]
    matches=[o for o in offers if o["status"]=="active" and o["slug"]==row["slug"] and o["locale"]==locale]
    if not matches:return ""
    return "".join(f'<aside class="side" aria-label="{esc(lab[6])}"><strong>{esc(lab[6])}</strong><p>{esc(lab[7])}</p><p>{esc(o["label"])} · {esc(o["marketLabel"])}</p><a href="{esc(o["href"])}" target="_blank" rel="sponsored noopener noreferrer" referrerpolicy="no-referrer" data-affiliate="{esc(o["advertiser"])}" data-placement="{esc(o["placement"])}" data-market="{esc(o["market"])}">{esc(lab[8])}</a></aside>' for o in matches)
def page_html(row,locale,rows,offers,day,edition_attr=""):
    d=doc(row,locale); lab=LABELS[locale]; pre=prefix(locale); r=route(row); u=BASE+pre+r; lang=LANGS[locale]
    alt="".join(f'<link rel="alternate" hreflang="{esc(v)}" href="{BASE+prefix(k)+r}">' for k,v in LANGS.items())+f'<link rel="alternate" hreflang="x-default" href="{BASE+r}">'
    navlangs=" · ".join(f'<a href="{prefix(k)+r}" hreflang="{LANGS[k]}" lang="{LANGS[k]}"'+(' aria-current="page"' if k==locale else '')+f'>{esc(n)}</a>' for k,n in LANG_NAMES.items())
    chip=f'<details class="language-chip"><summary aria-label="{esc(lab[3])}">{esc(LANG_NAMES[locale])}</summary><ul>'+''.join(f'<li><a href="{prefix(k)+r}" lang="{LANGS[k]}" hreflang="{LANGS[k]}">{esc(n)}</a></li>' for k,n in LANG_NAMES.items())+'</ul></details>'
    body="".join(f'<h2>{esc(s["heading"])}</h2>'+''.join(f'<p>{esc(p)}</p>' for p in s["paragraphs"]) for s in d["sections"])
    # Attribution links are inline, not the old Sources and further information panel.
    refs=' '.join(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer">{esc(lab[9])} {i+1}</a>' for i,s in enumerate(row["sources"]))
    body+='<p>'+refs+'</p>'
    rels="".join(f'<a href="{pre+route(other)}">{esc(doc(other,locale)["title"])}</a>' for other in rows if other!=row)
    schema={"@context":"https://schema.org","@type":"Article","headline":d["title"],"description":d["description"],"url":u,"inLanguage":lang,"datePublished":day,"dateModified":day,"author":{"@type":"Organization","name":"Acting UK"},"publisher":{"@type":"Organization","name":"Acting UK"},"mainEntityOfPage":{"@type":"WebPage","@id":u}}
    j=json.dumps(schema,ensure_ascii=False).replace("<","\\u003c")
    return f"""<!doctype html>
<html lang="{lang}"{edition_attr}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(d["title"])} | Acting UK</title><meta name="description" content="{esc(d["description"])}"><link rel="canonical" href="{u}">{alt}<meta name="robots" content="index,follow,max-image-preview:large"><meta property="og:type" content="article"><meta property="og:title" content="{esc(d["title"])}"><meta property="og:description" content="{esc(d["description"])}"><meta property="og:url" content="{u}"><meta property="og:site_name" content="Acting UK"><link rel="stylesheet" href="/assets/article.css"><link rel="stylesheet" href="/assets/language-chip.css?v=underline-sdr-1"><script type="application/ld+json">{j}</script></head>
<body><header><div class="wrap nav"><a class="logo" href="{pre}/">Acting<span> UK</span></a><nav class="navlinks"><a href="{pre}/guides/">{esc(lab[1])}</a><a href="{pre}/voice-acting-jobs/">{esc(lab[2])}</a></nav>{chip}</div></header>
<main id="main" class="wrap"><nav class="crumb"><a href="{pre}/">{esc(lab[0])}</a> › <a href="{pre}/guides/">{esc(lab[1])}</a> › <span aria-current="page">{esc(d["title"])}</span></nav><article><div class="hero"><span class="eyebrow">{esc(lab[4])}</span><h1>{esc(d["title"])}</h1><p class="lead">{esc(d["description"])}</p><p>Acting UK · <time datetime="{day}">{day}</time></p></div><div class="layout"><div class="content">{body}{links(row,locale,offers)}</div><aside class="side"><h2>{esc(lab[5])}</h2>{rels}<a href="{pre}/guides/self-tapes-that-work.html">{esc(lab[1])}</a><a href="{pre}/voice-acting-jobs/">{esc(lab[2])}</a></aside></div></article><p><strong>{esc(lab[3])}</strong> · {navlangs}</p></main><footer class="wrap footer"><a class="logo" href="{pre}/">Acting<span> UK</span></a><a href="{pre}/privacy/">{esc(PRIVACY[locale])}</a></footer><script src="/assets/analytics.js" defer></script></body></html>"""
def indexable(raw):return not Page(raw).held
def insert_context(site,locale,existing,targets,anchor=None):
    p=filename(site,locale,existing)
    if not p.is_file(): return
    s=p.read_text()
    if not indexable(s): return
    m=f'<div {MARKER}="true"><p><strong>{esc(LABELS[locale][5])}</strong></p>'+''.join(f'<p><a href="{prefix(locale)+route(t)}">{esc(doc(t,locale)["title"])}</a></p>' for t in targets)+'</div>'
    if MARKER in s:
        # This generator only overlays clean pages; a repeated run should be byte stable.
        if m not in s: raise ValueError("Unexpected outdated context marker "+str(p))
        return
    if anchor:
        pat=anchor
    else:pat=r'(<p\b[^>]*\bclass="lead"[^>]*>.*?</p>)'
    out,n=re.subn(pat,lambda x:x[1]+m,s,count=1,flags=re.S)
    if n!=1: raise ValueError("Missing anchor in "+str(p))
    p.write_text(out,encoding="utf-8")
def analytics(site,offers):
    p=site/"assets/analytics.js"
    if not p.is_file():raise ValueError("Missing existing analytics")
    original=p.read_text()
    entries={prefix(o["locale"])+"/guides/"+o["slug"]+".html":[o for o in offers if o["status"]=="active" and o["locale"]==o0["locale"] and o["slug"]==o0["slug"]] for o0 in offers if o0["status"]=="active" for o in [o0]}
    allow={k:[{x:v[x] for x in ("href","advertiser","placement","market")} for v in vals] for k,vals in entries.items()}
    if not allow:return
    key='    const link = event.target instanceof Element ? event.target.closest("a[data-affiliate]") : null;'
    body='\n    // BEGIN ACTINGUK CJ APPROVED OFFER ALLOWLIST\n    const approved = '+json.dumps(allow,ensure_ascii=True,separators=(",",":"))+';\n    const entry = link && (approved[location.pathname] || []).find(a => a.href === link.getAttribute("href") && a.advertiser === link.dataset.affiliate && a.placement === link.dataset.placement && a.market === link.dataset.market);\n    if (entry && entry.advertiser === "jalbum" && (document.querySelector("[data-jalbum-country]")?.value !== entry.market || document.querySelector("[data-jalbum-eligible]")?.hidden !== false)) return;\n    if (entry) { window.gtag?.("event", "affiliate_click", {advertiser: entry.advertiser, placement: entry.placement, language: document.documentElement.lang, market: entry.market, guide: location.pathname.split("/").pop()}); return; }\n    // END ACTINGUK CJ APPROVED OFFER ALLOWLIST'
    if "BEGIN ACTINGUK CJ APPROVED OFFER ALLOWLIST" in original:
        out=re.sub(r'\n    // BEGIN ACTINGUK CJ APPROVED OFFER ALLOWLIST.*?// END ACTINGUK CJ APPROVED OFFER ALLOWLIST',lambda _:body,original,flags=re.S)
    else:
        assert original.count(key)==1
        out=original.replace(key,key+body,1)
    p.write_text(out,encoding="utf-8")

JALBUM_HREF="https://www.tkqlhce.com/click-101970860-13320651"
JALBUM_SLUG="headshots-cvs-and-showreels"
JALBUM_COUNTRIES=("GB","DE","FR","ES","IT","JP","KR","CN","UA","US","CA")
# body, country prompt, English landing CTA, unsupported/no-selection fallback
GALLERY={
"":("A portfolio does not have to be another subscription. A clean, accessible gallery of selected photographs can be useful if you already need a public portfolio site, particularly for visitors whose first language is not English. It is optional: an ordinary secure link to a current headshot, an accurate CV and a short reel often does the job just as well. jAlbum is one commercial gallery-building option, not a casting service or a recommendation to spend money before applying.","Where will you buy from?","Visit jAlbum (English-language page)","Select an eligible country to see the advertising link. No purchase is required."),
"de":("Ein Portfolio muss nicht noch ein Abonnement bedeuten. Eine übersichtliche, frei zugängliche Galerie ausgewählter Fotos kann sinnvoll sein, wenn du ohnehin eine öffentliche Portfolio-Website brauchst. Sie ist freiwillig: Ein sicherer Link zu einem aktuellen Headshot, einem korrekten Lebenslauf und einem kurzen Showreel reicht häufig aus. jAlbum ist eine kommerzielle Galeriesoftware, kein Castingdienst und keine Aufforderung, vor einer Bewerbung Geld auszugeben.","In welchem Land kaufst du ein?","jAlbum besuchen (englischsprachige Seite)","Wähle ein berechtigtes Land, um den Werbelink zu sehen. Ein Kauf ist nicht erforderlich."),
"fr":("Un portfolio ne doit pas devenir un abonnement de plus. Une galerie claire et accessible de quelques photos peut être utile si vous avez déjà besoin d’un site de présentation public. Elle reste facultative : un lien sécurisé vers un portrait récent, un CV exact et une courte bande démo suffit souvent. jAlbum est une solution commerciale de création de galeries, pas un service de casting ni une invitation à payer avant une candidature.","Dans quel pays achèterez-vous ?","Visiter jAlbum (page en anglais)","Choisissez un pays éligible pour afficher le lien publicitaire. Aucun achat n’est requis."),
"es":("Un porfolio no tiene por qué convertirse en otra suscripción. Una galería clara y accesible con una selección de fotografías puede resultar útil si ya necesitas una web de presentación pública. Es opcional: muchas veces basta un enlace seguro a un retrato reciente, un currículum veraz y un videobook breve. jAlbum es una herramienta comercial para crear galerías, no un servicio de casting ni un motivo para gastar dinero antes de solicitar un trabajo.","¿Desde qué país comprarías?","Visitar jAlbum (página en inglés)","Selecciona un país admitido para ver el enlace publicitario. No es necesario comprar."),
"it":("Un portfolio non deve diventare un altro abbonamento. Una galleria chiara e accessibile di fotografie selezionate può essere utile se hai già bisogno di un sito pubblico di presentazione. È facoltativa: spesso è sufficiente un link sicuro a un ritratto recente, un curriculum accurato e uno showreel breve. jAlbum è uno strumento commerciale per creare gallerie, non un servizio di casting né un invito a spendere prima di candidarsi.","Da quale paese acquisteresti?","Visita jAlbum (pagina in inglese)","Seleziona un paese idoneo per vedere il link pubblicitario. Non è richiesto alcun acquisto."),
"uk":("Портфоліо не обов’язково має ставати ще однією підпискою. Проста доступна галерея відібраних фотографій може бути корисною, якщо вам уже потрібен відкритий сайт-портфоліо. Це необов’язково: часто вистачає безпечного посилання на актуальне фото, правдиве резюме й короткий шоурил. jAlbum — комерційний інструмент створення галерей, а не кастингова служба чи заклик витрачати кошти перед поданням заявки.","З якої країни ви купуватимете?","Відкрити jAlbum (сторінка англійською)","Оберіть країну, для якої пропозиція доступна, щоб побачити рекламне посилання. Купувати необов’язково."),
"ja":("ポートフォリオのために契約やサブスクリプションを増やす必要はありません。すでに公開ポートフォリオ用のサイトが必要なら、厳選した写真を見やすく整理したギャラリーが役立つこともあります。これは任意です。現在のヘッドショット、正確な履歴書、短いショーリールへの安全なリンクだけで十分な場合も多くあります。jAlbumはギャラリー作成用の商用ソフトであり、キャスティングサービスでも応募前の支出を勧めるものでもありません。","どの国から購入しますか？","jAlbumを開く（英語ページ）","対象国を選択すると広告リンクが表示されます。購入する必要はありません。"),
"ko":("포트폴리오 때문에 구독을 하나 더 늘릴 필요는 없습니다. 이미 공개 포트폴리오 사이트가 필요하다면 선별한 사진을 깔끔하게 정리한 갤러리가 유용할 수 있습니다. 필수는 아닙니다. 최신 헤드샷과 정확한 이력서, 짧은 쇼릴의 안전한 링크만으로도 충분한 경우가 많습니다. jAlbum은 갤러리 제작용 상업 소프트웨어이며 캐스팅 서비스가 아니고 지원 전에 돈을 쓰라는 권유도 아닙니다.","어느 국가에서 구매하시나요?","jAlbum 방문 (영어 페이지)","해당 국가를 선택하면 광고 링크를 볼 수 있습니다. 구매할 필요는 없습니다."),
"zh-cn":("作品集并不意味着必须再订阅一项服务。如果你本来就需要公开的个人作品网站，清晰易访问的精选照片图库可能会有帮助，但这并非必需：指向近期头像照、真实履历和简短表演集锦的安全链接，往往就足够了。jAlbum 是商业图库制作工具，不是选角服务，也不是建议你在申请工作前花钱。","你将从哪个国家或地区购买？","访问 jAlbum（英文页面）","选择适用的国家或地区后显示广告链接。无需购买。"),
}
COUNTRY_LABELS={
"":("United Kingdom","Germany","France","Spain","Italy","Japan","South Korea","China","Ukraine","United States","Canada","Other / not listed"),
"de":("Vereinigtes Königreich","Deutschland","Frankreich","Spanien","Italien","Japan","Südkorea","China","Ukraine","USA","Kanada","Sonstiges / nicht aufgeführt"),
"fr":("Royaume-Uni","Allemagne","France","Espagne","Italie","Japon","Corée du Sud","Chine","Ukraine","États-Unis","Canada","Autre / non indiqué"),
"es":("Reino Unido","Alemania","Francia","España","Italia","Japón","Corea del Sur","China","Ucrania","Estados Unidos","Canadá","Otro / no incluido"),
"it":("Regno Unito","Germania","Francia","Spagna","Italia","Giappone","Corea del Sud","Cina","Ucraina","Stati Uniti","Canada","Altro / non elencato"),
"uk":("Велика Британія","Німеччина","Франція","Іспанія","Італія","Японія","Південна Корея","Китай","Україна","США","Канада","Інша / не в списку"),
"ja":("英国","ドイツ","フランス","スペイン","イタリア","日本","韓国","中国","ウクライナ","米国","カナダ","その他・一覧にない国"),
"ko":("영국","독일","프랑스","스페인","이탈리아","일본","대한민국","중국","우크라이나","미국","캐나다","기타 / 목록에 없음"),
"zh-cn":("英国","德国","法国","西班牙","意大利","日本","韩国","中国","乌克兰","美国","加拿大","其他 / 未列出"),
}
def jalbum(site,config):
    if not config or config.get("status")!="active":return []
    assert config["href"]==JALBUM_HREF and config["markets"]==list(JALBUM_COUNTRIES)
    assert safe_text(config["approvalEvidence"])
    offers=[]
    for locale in LANGS:
        p=filename(site,locale,"/guides/"+JALBUM_SLUG+".html")
        if not p.is_file():raise ValueError("Missing reviewed portfolio guide: "+locale)
        s=p.read_text()
        canonical=Page(s)
        if canonical.held or canonical.canon!=[BASE+prefix(locale)+"/guides/"+JALBUM_SLUG+".html"]:raise ValueError("Invalid portfolio edition "+locale)
        label=LABELS[locale];body,prompt,cta,fallback=GALLERY[locale]
        choices='<option value="">—</option>'+''.join(f'<option value="{c}">{esc(n)}</option>' for c,n in zip(JALBUM_COUNTRIES+("OTHER",),COUNTRY_LABELS[locale]))
        block=f'<aside class="side" data-jalbum-picker="true" aria-label="{esc(label[6])}"><strong>{esc(label[6])} · jAlbum</strong><p>{esc(body)}</p><p>{esc(label[7])}</p><p><label for="jalbum-buyer-country">{esc(prompt)}</label> <select id="jalbum-buyer-country" data-jalbum-country autocomplete="off">{choices}</select></p><p data-jalbum-unavailable role="status">{esc(fallback)}</p><p data-jalbum-eligible hidden><a target="_blank" rel="sponsored noopener noreferrer" referrerpolicy="no-referrer" data-affiliate="jalbum" data-placement="portfolio-inline" data-market="">{esc(cta)}</a></p></aside>'
        if "data-jalbum-picker" not in s:
            # Sidebar belongs inside article body after substantive existing editorial, never in job card.
            if s.count("</article>")!=1:raise ValueError("Unexpected portfolio guide structure "+locale)
            s=s.replace("</article>",block+"</article>",1)
        elif block not in s:raise ValueError("Unexpected existing gallery block "+locale)
        script='<script src="/assets/cj-jalbum-market.js" defer></script>'
        if script not in s:s=s.replace("</body>",script+"</body>",1)
        p.write_text(s,encoding="utf-8")
        for market in JALBUM_COUNTRIES:offers.append({"slug":JALBUM_SLUG,"locale":locale,"status":"active","href":JALBUM_HREF,"advertiser":"jalbum","placement":"portfolio-inline","market":market})
    js="""(() => {
  'use strict';
  const root = document.querySelector('[data-jalbum-picker]');
  if (!root) return;
  const picker = root.querySelector('[data-jalbum-country]'), eligible = root.querySelector('[data-jalbum-eligible]'), unavailable = root.querySelector('[data-jalbum-unavailable]'), link = eligible?.querySelector('a[data-affiliate]');
  if (!picker || !eligible || !unavailable || !link) return;
  const eligibleMarkets = new Set("""+json.dumps(list(JALBUM_COUNTRIES),separators=(",",":"))+""");
  const reset = () => { picker.value = ''; eligible.hidden = true; unavailable.hidden = false; link.removeAttribute('href'); link.dataset.market = ''; };
  reset();
  picker.addEventListener('change', () => {
    const market = picker.value;
    if (!eligibleMarkets.has(market)) { eligible.hidden = true; unavailable.hidden = false; link.removeAttribute('href'); link.dataset.market = ''; return; }
    link.dataset.market = market;
    link.setAttribute('href', '"""+JALBUM_HREF+"""');
    eligible.hidden = false; unavailable.hidden = true;
  });
})();\n"""
    (site/"assets/cj-jalbum-market.js").write_text(js,encoding="utf-8")
    return offers

def generate(source,site):
    data=json.loads((source/"content/affiliate/guides.json").read_text())
    rows,offers=validate(data);day=data["date"]
    bykind={r["kind"]:r for r in rows}
    # Independent overlay permits the existing English fallback build but all emitted locale
    # pages require their corresponding site guides and voice hubs to be present/indexable.
    available=[]
    for locale in LANGS:
        a=filename(site,locale,"/guides/"); b=filename(site,locale,"/voice-acting-jobs/")
        if a.is_file() and b.is_file() and indexable(a.read_text()) and indexable(b.read_text()):available.append(locale)
    if set(available)!=set(LANGS):raise ValueError("Affiliate launch requires all nine actual site editions")
    ET.register_namespace("",NS);ET.register_namespace("xhtml",XHTML)
    xml=ET.Element(f"{{{NS}}}urlset")
    outputs={}
    editions={}
    for locale in LANGS:
        raw=filename(site,locale,"/guides/").read_text()
        m=re.search(r'<html\b[^>]*?\s(data-au-edition="[^"]*")',raw)
        if locale and not m:raise ValueError("Missing localized navigation "+locale)
        editions[locale]=" "+m[1] if m else ""
    for row in rows:
        r=route(row)
        for locale in LANGS:
            p=filename(site,locale,r); raw=page_html(row,locale,rows,offers,day,editions[locale])
            obj=Page(raw); assert obj.canon==[BASE+prefix(locale)+r] and obj.lang==LANGS[locale] and not obj.held
            assert len(obj.alts)==10 and dict(obj.alts)=={**{v:BASE+prefix(k)+r for k,v in LANGS.items()},"x-default":BASE+r}
            outputs[p]=raw
            item=ET.SubElement(xml,f"{{{NS}}}url")
            ET.SubElement(item,f"{{{NS}}}loc").text=BASE+prefix(locale)+r
            ET.SubElement(item,f"{{{NS}}}lastmod").text=day
            for lang,href in obj.alts:ET.SubElement(item,f"{{{XHTML}}}link",{"rel":"alternate","hreflang":lang,"href":href})
    for p,raw in outputs.items():
        p.parent.mkdir(parents=True,exist_ok=True);p.write_text(raw,encoding="utf-8")
    for locale in LANGS:
        insert_context(site,locale,"/guides/self-tapes-that-work.html",[bykind["selftape"],bykind["audition"]])
        insert_context(site,locale,"/guides/",rows)
        insert_context(site,locale,"/voice-acting-jobs/",[bykind["voice"]],r'(<section\b[^>]*\bid="craft"[^>]*>.*?<h2\b[^>]*>.*?</h2>)')
    ET.indent(xml,space="  ")
    (site/"affiliate-sitemap.xml").write_bytes(ET.tostring(xml,encoding="utf-8",xml_declaration=True)+b"\n")
    robots=site/"robots.txt"
    s=robots.read_text()
    directive=f"Sitemap: {BASE}/affiliate-sitemap.xml"
    if directive not in s:robots.write_text(s.rstrip()+"\n"+directive+"\n")
    gallery_offers=jalbum(site,data.get('jalbum'))
    analytics(site,offers+gallery_offers)
    print(f"Built {len(outputs)} distinct canonical affiliate editorial pages; {sum(x['status']=='active' for x in offers)} approved placements.")
if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--source",type=Path,required=True);p.add_argument("--site",type=Path,required=True)
    a=p.parse_args();generate(a.source,a.site)

