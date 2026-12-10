import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const languages = JSON.parse(readFileSync(new URL('./locales.json', import.meta.url), 'utf8'));
const site = 'https://actinguk.com';
const pages = [
  { route: '/', title: 'paper', intro: 'deck', label: 'home' },
  { route: '/guides/actor-calendar/', title: 'calendar', intro: 'calendarDeck', label: 'calendar' },
  { route: '/casting-opportunities/', title: 'jobs', intro: 'jobsDeck', label: 'jobs' }
];
const escape = value => value.replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const localPath = (locale, route) => '/' + locale + route;
export function render() {
  const output = new Map();
  for (const [locale, copy] of Object.entries(languages)) for (const page of pages) {
    const t = key => escape(copy[key]);
    const nav = pages.map(item =>
      '<a href="' + localPath(locale, item.route) + '"' + (item === page ? ' aria-current="page"' : '') + '>' + t(item.label) + '</a>'
    ).join('');
    const switcher = Object.entries(languages).map(([key, data]) =>
      '<a lang="' + data.lang + '" href="' + localPath(key, page.route) + '"' + (key === locale ? ' aria-current="page"' : '') + '>' + escape(data.label) + '</a>'
    ).join('');
    output.set(localPath(locale, page.route), '<!doctype html>\n<html lang="' + copy.lang + '"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex, nofollow"><title>' + t(page.title) + ' | Acting UK</title><style>body{margin:0;background:#f6f3eb;color:#201e1a;font:1rem/1.55 system-ui,sans-serif}header,main,footer{max-width:52rem;margin:auto;padding:1rem 1.3rem}header{border-bottom:1px solid #ccc}nav{display:flex;flex-wrap:wrap;gap:.7rem 1rem;margin:1rem 0}a{color:#613525;text-underline-offset:.22em}a[aria-current]{font-weight:bold}h1{font-size:clamp(1.85rem,5vw,3.8rem);line-height:1.08;overflow-wrap:anywhere}p{max-width:42rem}</style></head><body><header><strong>Acting UK</strong><nav aria-label="Acting UK">' + nav + '</nav><nav aria-label="' + t('language') + '">' + switcher + '<a lang="en-GB" href="' + site + page.route + '">English</a></nav></header><main><h1>' + t(page.title) + '</h1><p>' + t(page.intro) + '</p><p><a href="' + site + page.route + '">' + t('original') + '</a></p></main><footer>Acting UK · <span lang="en">Translation preview</span></footer></body></html>\n');
  }
  return output;
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const target = resolve(process.argv[2] || '');
  if (!process.argv[2] || existsSync(target)) throw Error('Pass a new directory outside the published site.');
  for (const [route, html] of render()) {
    const file = join(target, route.slice(1), 'index.html');
    mkdirSync(dirname(file), { recursive: true });
    writeFileSync(file, html, { flag: 'wx' });
  }
  console.log('Rendered ' + render().size + ' noindex preview pages.');
}
