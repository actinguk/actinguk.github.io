/* Local, progressively enhanced agency directory filters. */
(() => {
  const board = document.getElementById('voice-agency-grid');
  const bar = document.querySelector('[data-agency-filters]');
  if (!board || !bar) return;
  const cards = [...board.querySelectorAll('article[data-agency-region]')];
  const filters = [...bar.querySelectorAll('select[data-agency-filter]')];
  const counter = document.querySelector('[data-agency-count]');
  const empty = document.getElementById('voice-agency-empty');
  function update() {
    let count = 0;
    for (const card of cards) {
      card.hidden = !filters.every(select => {
        if (select.value === 'all') return true;
        const field = select.getAttribute('data-agency-filter');
        const actual = card.getAttribute('data-agency-' + field) || '';
        return field === 'specialisms' ? actual.split(/\s+/).includes(select.value) : actual === select.value;
      });
      if (!card.hidden) count++;
    }
    if (counter) counter.textContent = String(count);
    if (empty) empty.hidden = count !== 0;
  }
  for (const select of filters) select.addEventListener('change', update);
  if (filters.length) bar.hidden = false;
  update();
})();
