'use strict';
const lang = document.querySelector('header .language-chip');
if (lang) {
 document.addEventListener('click', e => { if (!lang.contains(e.target)) lang.open = false; });
 document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && lang.open) { lang.open = false; lang.querySelector('summary').focus(); }
 });
}
