(() => {
  "use strict";
  const buttons = Array.from(document.querySelectorAll("#filters button[data-filter]"));
  const items = Array.from(document.querySelectorAll("#questionsList article.qa"));
  const input = document.getElementById("search");
  const clear = document.getElementById("clear");
  const result = document.getElementById("result");
  const empty = document.getElementById("empty");
  if (!buttons.length || !items.length || !input || !clear || !result?.dataset.journalCount || !empty) return;
  const lang = document.documentElement.lang;
  const number = new Intl.NumberFormat(lang);
  const normalize = text => text.toLocaleLowerCase(lang).normalize("NFKD").replace(/\p{M}/gu, "");
  // Legacy English full-answer aliases remain searchable, but localized visible text comes first.
  const corpus = items.map(item => normalize((item.textContent || "") + " " + (item.dataset.search || "")));
  let topic = "All";
  function filter() {
    let shown = 0;
    const terms = normalize(input.value).trim().split(/\s+/).filter(Boolean);
    items.forEach((item, index) => {
      const matches = (topic === "All" || topic === item.dataset.topic) && terms.every(word => corpus[index].includes(word));
      item.hidden = !matches;
      if (matches) shown++;
    });
    result.textContent = result.dataset.journalCount
      .replace("{shown}", number.format(shown)).replace("{total}", number.format(items.length));
    empty.hidden = shown !== 0;
    buttons.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.filter === topic)));
  }
  function reset() { input.value = ""; topic = "All"; filter(); }
  function openHash() {
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    const item = document.getElementById(id);
    if (!items.includes(item)) return;
    if (item.hidden) reset();
    const link = item.querySelector("a.qa-link[href]");
    if (link) location.replace(link.href);
  }
  buttons.forEach(button => button.addEventListener("click", () => { topic = button.dataset.filter; filter(); }));
  input.addEventListener("input", filter);
  clear.addEventListener("click", () => { reset(); input.focus(); });
  window.addEventListener("hashchange", openHash);
  filter();
  openHash();
})();
