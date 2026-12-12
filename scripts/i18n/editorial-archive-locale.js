(() => {
  const input = document.querySelector('[data-archive-search]');
  const controls = input?.closest('[data-archive-controls]');
  const status = controls?.querySelector('[role="status"]');
  const more = document.querySelector('[data-archive-more]');
  const cards = [...document.querySelectorAll('.newsroom-archive-stories .links-grid > a.tile')];
  if (!input || !controls || !status || !more || !cards.length) return;
  const ui = JSON.parse(controls.dataset.archiveLocale);
  const lang = document.documentElement.lang;
  const number = new Intl.NumberFormat(lang);
  const batch = 12;
  const normalise = (string) => string.normalize('NFKD').toLocaleLowerCase(lang)
    .replace(/\p{M}/gu,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
  const entries = cards.map(card => ({
    card,
    text: normalise([...card.querySelectorAll(':scope > strong, :scope > p, :scope > .eyebrow')]
      .map(part => part.textContent).join(' ')),
  }));
  let limit = batch;
  const render = (moveFocus = false) => {
    const words = normalise(input.value).split(' ').filter(Boolean);
    const matching = entries.filter(entry => words.every(word => entry.text.includes(word)));
    const visible = matching.slice(0, limit);
    const shown = new Set(visible);
    entries.forEach(entry => { entry.card.hidden = !shown.has(entry); });
    status.textContent = matching.length === 0 ? ui.empty
      : ui.status.replace('{shown}',number.format(visible.length)).replace('{total}',number.format(matching.length));
    if (moveFocus) visible[limit - batch]?.card.focus();
    more.hidden = visible.length === matching.length;
    more.textContent = words.length ? ui.more : ui.earlier;
  };
  input.addEventListener('input', () => { limit = batch; render(); });
  more.addEventListener('click', () => { limit += batch; render(true); });
  controls.hidden = false;
  render();
})();
