(() => {
  const input = document.querySelector('[data-archive-search]');
  const controls = input?.closest('[data-archive-controls]');
  const status = controls?.querySelector('[role="status"]');
  const more = document.querySelector('[data-archive-more]');
  const cards = [...document.querySelectorAll('.newsroom-archive-stories .links-grid > a.tile')];
  if (!input || !controls || !status || !more || !cards.length) return;
  const batch = 12;
  const normalise = (string) => string.normalize('NFKD').toLocaleLowerCase('en-GB')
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
    status.textContent = matching.length === 0 ? 'No stories found. Try a different title, name or topic.'
      : `Showing ${visible.length} of ${matching.length} ${matching.length === 1 ? 'story' : 'stories'}`;
    if (moveFocus) visible[limit - batch]?.card.focus();
    more.hidden = visible.length === matching.length;
    more.textContent = words.length ? 'Show more results' : 'Show earlier stories';
  };
  input.addEventListener('input', () => { limit = batch; render(); });
  more.addEventListener('click', () => { limit += batch; render(true); });
  controls.hidden = false;
  render();
})();
