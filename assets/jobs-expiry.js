/* A UTC cutoff is an instant, not the visitor's local calendar date. */
(() => {
  const nodes = [...document.querySelectorAll('article[data-job-expires]')];
  const jobs = nodes.map(element => ({
    element,
    cutoff: Date.parse(element.getAttribute('data-job-expires'))
  })).filter(job => Number.isFinite(job.cutoff));
  let timer;
  function refresh() {
    clearTimeout(timer);
    const now = Date.now();
    let next = Infinity;
    for (const {element, cutoff} of jobs) {
      if (!element.isConnected) continue;
      if (now >= cutoff) element.remove();
      else next = Math.min(next, cutoff);
    }
    if (Number.isFinite(next)) {
      // Chunk large delays to avoid the signed 32-bit setTimeout ceiling.
      timer = setTimeout(refresh, Math.min(next - now, 2147483647));
    }
  }
  document.addEventListener('visibilitychange', refresh);
  window.addEventListener('pageshow', refresh);
  refresh();
})();
