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
  const URGENT_WINDOW = 48 * 60 * 60 * 1000;
  const hasUrgentFilter = buttons.some(button => button.getAttribute('data-job-filter') === 'closing48');
  const hasClosingDeadline = item => item.getAttribute('data-job-kind') === 'casting' &&
    item.getAttribute('data-job-closing') === 'true';
  function isClosingSoon(item, now) {
    if (!hasClosingDeadline(item)) return false;
    const remaining = Date.parse(item.getAttribute('data-job-expires')) - now;
    return remaining > 0 && remaining <= URGENT_WINDOW;
  }
  const voiceBoard = document.getElementById('voice-job-grid');
  const voiceBar = document.querySelector('[data-voice-filters]');
  const voiceEmpty = document.getElementById('voice-filter-empty');
  const voiceCount = document.getElementById('voice-job-count');
  const voiceFilters = voiceBar ? [...voiceBar.querySelectorAll('select[data-voice-filter]')] : [];
  function updateVoice() {
    if (!voiceBoard) return;
    const cards = [...voiceBoard.querySelectorAll('article[data-job-expires]')];
    for (const select of voiceFilters) {
      const field = select.getAttribute('data-voice-filter');
      const available = new Set(cards.map(card => card.getAttribute('data-voice-' + field)));
      for (const option of select.options) option.disabled = option.value !== 'all' && !available.has(option.value);
      if (select.selectedOptions[0]?.disabled) select.value = 'all';
      const label = select.closest('label');
      if (label) label.hidden = available.size < 2;
    }
    let matches = 0, roles = 0;
    for (const card of cards) {
      card.hidden = !voiceFilters.every(select => select.value === 'all' ||
        card.getAttribute('data-voice-' + select.getAttribute('data-voice-filter')) === select.value);
      if (!card.hidden) { matches++; roles += Number(card.getAttribute("data-voice-role-count") || 0); }
    }
    const counter = voiceCount?.querySelector('[data-voice-count]');
    if (counter) counter.textContent = String(matches);
    const roleCounter = voiceCount?.querySelector("[data-voice-roles]");
    if (roleCounter) roleCounter.textContent = String(roles);
    if (voiceEmpty) voiceEmpty.hidden = matches !== 0;
    if (voiceBar) voiceBar.hidden = !voiceFilters.some(select => !select.closest('label')?.hidden);
  }
  for (const select of voiceFilters) select.addEventListener('change', updateVoice);
  function updateBoard(now) {
    if (!board) return;
    const active = [...board.querySelectorAll('article[data-job-kind]')];
    const counts = {paid: active.length, casting: 0, job: 0, closing48: 0};
    let matches = 0;
    for (const item of active) {
      const kind = item.getAttribute('data-job-kind');
      if (kind === 'casting' || kind === 'job') counts[kind]++;
      const urgent = isClosingSoon(item, now);
      if (urgent) counts.closing48++;
      item.hidden = filter === 'closing48' ? !urgent : filter !== 'paid' && filter !== kind;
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
    refresh();
  });
  if (filterBar) filterBar.hidden = false;
  function refresh() {
    clearTimeout(timer);
    const now = Date.now();
    let next = Infinity;
    for (const {element, cutoff} of jobs) {
      if (!element.isConnected) continue;
      if (now >= cutoff) element.remove();
      else {
        next = Math.min(next, cutoff);
        // Refresh at the instant a published casting deadline enters the window.
        // Review cutoffs and event times do not generate urgency.
        if (hasUrgentFilter && board?.contains(element) && hasClosingDeadline(element) && cutoff - URGENT_WINDOW > now) {
          next = Math.min(next, cutoff - URGENT_WINDOW);
        }
      }
    }
    updateBoard(now);
    updateVoice();
    if (Number.isFinite(next)) {
      // Chunk large delays to avoid the signed 32-bit setTimeout ceiling.
      timer = setTimeout(refresh, Math.min(next - now, 2147483647));
    }
  }
  document.addEventListener('visibilitychange', refresh);
  window.addEventListener('pageshow', refresh);
  refresh();
})();
