(() => {
  const q = document.getElementById("coach-search");
  const filter = document.getElementById("coach-filter");
  const clear = document.getElementById("coach-clear");
  const count = document.getElementById("coach-count");
  const empty = document.getElementById("coach-empty");
  const cards = [...document.querySelectorAll(".coach-card")];
  const groups = [...document.querySelectorAll(".coach-group")];
  if (!(q && filter && clear && count?.dataset.coachCount && empty && cards.length)) return;

  // Fold accents on Latin letters but preserve meaningful marks in other scripts,
  // including Japanese voiced kana and the Ukrainian letters ї and й.
  function normalize(value, joinNames = false) {
    return value.normalize("NFKC").normalize("NFD")
      .replace(/(\p{Script=Latin})\p{Mark}+/gu, "$1").normalize("NFC").toLowerCase()
      .replace(/['’ʼ]/gu, joinNames ? "" : " ")
      .replace(/[^\p{Letter}\p{Number}\p{Mark}]+/gu, " ").trim();
  }

  const search = new Map(cards.map(card => {
    const words = [card.dataset.search || "",
      ...[...card.querySelectorAll("h3,.eyebrow,p")].map(node => node.textContent)].join(" ");
    return [card, normalize(words) + " " + normalize(words, true)];
  }));

  function render() {
    const words = normalize(q.value).split(" ").filter(Boolean);
    let shown = 0;
    for (const card of cards) {
      const match = (!filter.value || card.dataset.kind === filter.value)
        && words.every(word => search.get(card).includes(word));
      card.hidden = !match;
      if (match) ++shown;
    }
    for (const group of groups) {
      group.hidden = !group.querySelector(".coach-card:not([hidden])");
    }
    count.textContent = count.dataset.coachCount
      .replace("{shown}", String(shown)).replace("{total}", String(cards.length));
    empty.hidden = shown !== 0;
  }

  q.addEventListener("input", render);
  filter.addEventListener("change", render);
  clear.addEventListener("click", () => {
    q.value = "";
    filter.value = "";
    render();
    q.focus();
  });
})();
