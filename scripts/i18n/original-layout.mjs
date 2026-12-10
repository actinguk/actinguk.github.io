import { createHash } from 'node:crypto';
import { cpSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const load = file => JSON.parse(readFileSync(new URL(file, import.meta.url), 'utf8'));
const copies = load('./calendar-2026-12-10.json');
const languages = load('./locales.json');
export const route = '/guides/actor-calendar/2026-12-10.html';
const sha = '5c6ec2a9cdd7ab7574065f59cae0cac825660732b93fec71ff3cec2f9a705b11';
const escape = s => s.replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const site = 'https://actinguk.com';
export function localizeCalendar(source, locale) {
  if (createHash('sha256').update(source).digest('hex') !== sha) {
    throw Error('Calendar source changed: review every translation before updating the checksum.');
  }
  if (!Object.hasOwn(copies, locale)) throw Error('Unsupported locale.');
  const copy = copies[locale], ui = languages[locale];
  if (Object.values(copy).some(v => typeof v !== 'string' || !v.trim())) throw Error('Empty translation string.');
  const date = new Intl.DateTimeFormat(ui.lang, { dateStyle:'long', timeZone:'Europe/London' }).format(new Date('2026-12-10T12:00:00Z'));
  const strings = {
    'Actor briefing: 10th December 2026':copy.title,
    '10th December 2026':date,
    'The Actor’s Paper / Dates that matter':ui.paper+' / '+copy.dates,
    'The 2027 industry programme is scheduled to go live on this date, before the January festival.':copy.event1+' · '+copy.event2,
    'Skip to content':copy.skip,'Main navigation':copy.mainNav,'Breadcrumb':copy.crumb,
    'Industry news':ui.news,'Casting opportunities':ui.jobs,'London Fringe':ui.theatre,
    'Home':ui.home,'Actor calendar':ui.calendar,'Briefing':copy.briefing,'Industry dates':copy.industry,
    'Illustration: Acting UK':copy.credit,'At a glance':copy.glance,'Why it might interest you':copy.why,
    'How to book':copy.book,'What to watch for':copy.watch,'Official details and next steps':copy.official,
    'Back to the calendar':copy.back,'Editorial policy':copy.policy,'Contact':copy.contact,'Follow':copy.follow,
    'London Short Film Festival announces its industry programme':copy.event1,'WhatsOnStage shortlist announced':copy.event2
  };
  let count=0;
  let html = source.replace(/(<div class="calendar-brief-section"><h3>[^<]+<\/h3><p>)([^<]*)(<\/p>)/g,
    (_, prefix, body, suffix) => prefix+escape(copy['p'+(++count)])+suffix);
  if (count!==6) throw Error('Unexpected calendar structure.');
  html = html
    .replace('<html lang="en-GB">','<html lang="'+ui.lang+'">')
    .replace(/<meta name="robots" content="index,follow">/,'<meta name="robots" content="noindex,nofollow">')
    .replace(/<link rel="canonical"[^>]*>|<meta property="og:url"[^>]*>|<script\b[^>]*>[\s\S]*?<\/script>/g,'')
    .replace(/>([^<>]+)</g,(m,value)=>strings[value] ? '>'+escape(strings[value])+'<' : m)
    .replace(/(aria-label|content)="([^"]+)"/g,(m,attr,value)=>strings[value] ? attr+'="'+escape(strings[value])+'"' : m)
    .replace(/<title>[^<]+<\/title>/,'<title>'+escape(copy.title)+' | Acting UK</title>')
    .replace(/href="(\/(?!assets\/|\/)[^"]*)"/g,(_,path)=>'href="'+site+path+'"');
  const links = Object.entries(languages).map(([key, data])=>'<a lang="'+data.lang+'" href="/'+key+route+'"'+(key===locale?' aria-current="page"':'')+'>'+escape(data.label)+'</a>').join(' ');
  const langNav = '<nav class="crumb" aria-label="'+escape(ui.language)+'" data-language-picker><a lang="en-GB" href="'+site+route+'">English</a> '+links+'</nav>';
  return html.replace(/(<main\b[^>]+>)/,'$1'+langNav).replace('</head>','<style>[data-language-picker]{display:flex;flex-wrap:wrap;gap:.45rem .85rem}[data-language-picker] [aria-current]{font-weight:bold;text-decoration:underline}.navlinks{flex-wrap:wrap}.actor-calendar{overflow-wrap:anywhere}</style></head>');
}

if (process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  const repo=resolve(process.argv[2]), output=resolve(process.argv[3]);
  if (repo===output || output.startsWith(repo+'/assets/')) throw Error('Choose a separate preview directory.');
  const src=readFileSync(join(repo,route.slice(1)),'utf8');
  for (const locale of Object.keys(languages)) {
    const path=join(output,locale,route.slice(1));
    mkdirSync(dirname(path),{recursive:true});
    writeFileSync(path,localizeCalendar(src,locale),{flag:'wx'});
  }
  for (const asset of ['article.css','actor-calendar.css','diary-cinema.svg','acting-uk-logo-transparent-20261204.webp']) {
    mkdirSync(join(output,'assets'),{recursive:true});
    cpSync(join(repo,'assets',asset),join(output,'assets',asset),{force:false,errorOnExist:true});
  }
}
