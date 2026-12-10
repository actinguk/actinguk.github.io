'use strict';
const lang = document.querySelector('header .language-chip');
if (lang) {
 const parent = lang.closest('header')?.parentElement;
 // The shared masthead may still be the cached version. Preserve the exact
 // server-rendered node, link state and accessible names if it replaces the header.
 if (parent && typeof MutationObserver !== 'undefined') {
  const observer = new MutationObserver(() => {
   const masthead = document.querySelector('#acting-uk-header .auk-masthead');
   if (!masthead) return;
   if (!lang.isConnected) masthead.appendChild(lang);
   observer.disconnect();
  });
  observer.observe(parent, {childList: true});
 }
 document.addEventListener('click', e => { if (!lang.contains(e.target)) lang.open = false; });
 document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && lang.open) { lang.open = false; lang.querySelector('summary').focus(); }
 });
}

const original = document.querySelector('[data-reading-original]');
if (original) {
 const from = new URLSearchParams(location.search).get('page');
 const base = original.dataset.readingPath || '/';
 const raw = base === '/' && from ? from : base + location.search + location.hash;
 // English fallback is strictly a same-site, root-relative user choice.
 if (raw.startsWith('/') && !raw.startsWith('//') && !/[\\\u0000-\u001f]/.test(raw)) {
  const target = new URL(raw, location.origin);
  if (target.origin === location.origin && target.pathname.startsWith('/')) original.href = target.pathname + target.search + target.hash;
 }
}

// For a noncanonical internal alias, changing editions must keep the same missing destination.
if (original?.dataset.readingPath === '/' && location.pathname.endsWith('/available/')) {
 const from = new URLSearchParams(location.search).get('page');
 if (from && from.startsWith('/') && !from.startsWith('//') && !/[\\\u0000-\u001f]/.test(from)) {
  const target = new URL(from, location.origin);
  if (target.origin === location.origin) for (const link of document.querySelectorAll('.language-chip a')) {
   if (link.lang === 'en-GB') link.href = target.pathname + target.search + target.hash;
   else if (link.pathname.endsWith('/available/')) link.search = new URLSearchParams({page: from}).toString();
  }
 }
}
