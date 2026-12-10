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
