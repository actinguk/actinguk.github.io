/* A UTC cutoff is an instant, not the visitor's local calendar date. */
(() => {
  const nodes = [...document.querySelectorAll('article[data-job-expires]')];
  const jobs = nodes.map(element => ({
    element,
    cutoff: Date.parse(element.getAttribute('data-job-expires'))
  })).filter(job => Number.isFinite(job.cutoff));
  let timer;
  const board = document.getElementById('paid-opportunity-grid');
  const filterBar = document.querySelector('[data-job-filters]');
  const empty = document.getElementById('paid-filter-empty');
  const buttons = filterBar ? [...filterBar.querySelectorAll('button[data-job-filter]')] : [];
  let filter = 'paid';
  function updateBoard() {
    if (!board) return;
    const active = [...board.querySelectorAll('article[data-job-kind]')];
    const counts = {paid: active.length, casting: 0, job: 0};
    let matches = 0;
    for (const item of active) {
      const kind = item.getAttribute('data-job-kind');
      if (kind === 'casting' || kind === 'job') counts[kind]++;
      item.hidden = filter !== 'paid' && filter !== kind;
      if (!item.hidden) matches++;
    }
    for (const count of document.querySelectorAll('[data-job-count-for]')) {
      count.textContent = String(counts[count.getAttribute('data-job-count-for')] || 0);
    }
    if (empty) empty.hidden = matches !== 0;
    for (const button of buttons) button.setAttribute('aria-pressed', String(button.getAttribute('data-job-filter') === filter));
  }
  for (const button of buttons) button.addEventListener('click', () => {
    filter = button.getAttribute('data-job-filter');
    updateBoard();
  });
  if (filterBar) filterBar.hidden = false;
  function refresh() {
    clearTimeout(timer);
    const now = Date.now();
    let next = Infinity;
    for (const {element, cutoff} of jobs) {
      if (!element.isConnected) continue;
      if (now >= cutoff) element.remove();
      else next = Math.min(next, cutoff);
    }
    updateBoard();
    if (Number.isFinite(next)) {
      // Chunk large delays to avoid the signed 32-bit setTimeout ceiling.
      timer = setTimeout(refresh, Math.min(next - now, 2147483647));
    }
  }
  document.addEventListener('visibilitychange', refresh);
  window.addEventListener('pageshow', refresh);
  refresh();
})();
