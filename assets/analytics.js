/* One shared, accessible site masthead across homepage, guides, directory,
   Journal, Industry News, London Fringe and all new editorial pages.
   This runs separately from tracking and respects analytics opt-outs. */
(() => {
  "use strict";
  const install = () => {
    const existing = document.querySelector("body > header") || document.querySelector("header");
    if (!existing || !existing.querySelector("nav") || document.getElementById("acting-uk-header")) return;

    const destinations = [
      ["Start here", "/#start"],
      ["Training", "/training/"],
      ["Agents", "/agents/"],
      ["Casting", "/casting/"],
      ["Coaches", "/coaches.html"],
      ["Guides", "/guides/"],
      ["Journal", "/journal.html"],
      ["News", "/news/"],
      ["London Fringe", "/london-fringe-theatre/"]
    ];
    const style = document.createElement("style");
    style.id = "acting-uk-navigation-style";
    style.textContent = [
      "#acting-uk-header{position:sticky!important;top:0!important;z-index:100!important;background:rgba(245,242,235,.97)!important;backdrop-filter:blur(12px);border-bottom:1px solid #d9d7ce;color:#20211d;}",
      "#acting-uk-header *,#acting-uk-header *::before,#acting-uk-header *::after{box-sizing:border-box;}",
      "#acting-uk-header .auk-masthead{width:100%;max-width:1260px;margin:0 auto;padding-inline:var(--site-gutter,48px);min-height:76px;display:flex;align-items:center;justify-content:space-between;gap:20px;position:relative;}",
      "#acting-uk-header .auk-logo{flex:none;white-space:nowrap;text-decoration:none;color:#20211d;font:900 23px/1.2 Arial,Helvetica,sans-serif;letter-spacing:-.1em;}",
      "#acting-uk-header .auk-logo span{color:#777b65;letter-spacing:-.08em;}",
      "#acting-uk-header .auk-links{display:flex;align-items:center;justify-content:flex-end;flex-wrap:nowrap;gap:clamp(9px,1.4vw,18px);min-width:0;margin-left:auto;}",
      "#acting-uk-header .auk-links a{color:#20211d;text-decoration:none;white-space:nowrap;font:700 13px/1.5 Arial,Helvetica,sans-serif;letter-spacing:0;}",
      "#acting-uk-header .auk-links a:hover{text-decoration:underline;}",
      "#acting-uk-header a:focus-visible,#acting-uk-header button:focus-visible{outline:3px solid #879a20;outline-offset:3px;}",
      "#acting-uk-header .auk-toggle{display:none;border:0;background:transparent;color:#20211d;cursor:pointer;width:44px;height:44px;flex:none;align-items:center;justify-content:center;padding:0;font:26px/1 Arial,Helvetica,sans-serif;}",
      "@media(max-width:1060px){",
      "  #acting-uk-header .auk-masthead{min-height:65px;}",
      "  #acting-uk-header .auk-toggle{display:flex;}",
      "  #acting-uk-header .auk-links{display:none;position:absolute;left:var(--site-gutter,24px);right:var(--site-gutter,24px);top:100%;background:#f5f2eb;border:1px solid #d9d7ce;box-shadow:0 12px 20px rgba(0,0,0,.12);padding:9px 12px;z-index:101;flex-direction:column;align-items:stretch;gap:0;max-height:calc(100vh - 85px);overflow-y:auto;}",
      "  #acting-uk-header .auk-links.is-open{display:flex;}",
      "  #acting-uk-header .auk-links a{display:flex;align-items:center;min-height:44px;padding:8px 10px;white-space:normal;}",
      "}",
      "@media(max-width:950px){#acting-uk-header .auk-masthead{padding-inline:var(--site-gutter,24px);}}",
      "@media(max-width:650px){#acting-uk-header .auk-masthead{padding-inline:var(--site-gutter,17px);}#acting-uk-header .auk-links{left:var(--site-gutter,17px);right:var(--site-gutter,17px);}}",
      "@media(prefers-reduced-motion:reduce){#acting-uk-header *{scroll-behavior:auto!important;}}"
    ].join("\n");
    document.head.appendChild(style);

    const masthead = document.createElement("header");
    masthead.id = "acting-uk-header";
    const anchors = destinations.map(([label, path]) => {
      const current = location.pathname === path || (path.endsWith("/") && location.pathname === path + "index.html");
      return '<a href="' + path + '"' + (current ? ' aria-current="page"' : "") + ">" + label + "</a>";
    }).join("");
    masthead.innerHTML =
      '<div class="auk-masthead">' +
        '<a class="auk-logo" href="/" aria-label="Acting UK homepage">Acting<span> UK</span></a>' +
        '<nav class="auk-links" id="acting-uk-menu-links" aria-label="Main navigation">' + anchors + '</nav>' +
        '<button type="button" class="auk-toggle" aria-label="Open navigation" aria-controls="acting-uk-menu-links" aria-expanded="false">☰</button>' +
      '</div>';
    existing.replaceWith(masthead);

    const menu = masthead.querySelector(".auk-links");
    const toggle = masthead.querySelector(".auk-toggle");
    const closeMenu = () => {
      menu.classList.remove("is-open");
      toggle.setAttribute("aria-expanded", "false");
      toggle.setAttribute("aria-label", "Open navigation");
    };
    toggle.addEventListener("click", () => {
      const expanded = menu.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(expanded));
      toggle.setAttribute("aria-label", expanded ? "Close navigation" : "Open navigation");
    });
    menu.addEventListener("click", event => {
      if (event.target.closest("a")) closeMenu();
    });
    document.addEventListener("click", event => {
      if (!masthead.contains(event.target)) closeMenu();
    });
    document.addEventListener("keydown", event => {
      if (event.key === "Escape" && menu.classList.contains("is-open")) {
        closeMenu();
        toggle.focus();
      }
    });
    if (window.matchMedia) {
      window.matchMedia("(min-width: 1061px)").addEventListener("change", closeMenu);
    }
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", install, { once: true });
  } else {
    install();
  }
})();

/* Acting UK analytics: no cookies or persistent IDs. Public tracking only. */
(() => {
  "use strict";
  if (navigator.globalPrivacyControl === true || navigator.doNotTrack === "1" || window.doNotTrack === "1") return;
  if (location.pathname.startsWith("/statistics/")) return;
  if (document.querySelector('meta[http-equiv="refresh"]')) return;
  const endpoint = "https://actinguk-analytics.actinguk.workers.dev/collect";
  const path = location.pathname;
  const ref = (() => {
    try { return document.referrer ? new URL(document.referrer).origin : ""; }
    catch { return ""; }
  })();
  function send(type, detail = "") {
    const data = JSON.stringify({ type, path, ref, detail });
    try {
      if (navigator.sendBeacon) {
        navigator.sendBeacon(endpoint, new Blob([data], { type: "text/plain" }));
      } else {
        fetch(endpoint, { method: "POST", body: data, mode: "no-cors", keepalive: true, headers: { "Content-Type": "text/plain" } }).catch(() => {});
      }
    } catch { /* Analytics must never affect the site */ }
  }
  send("pageview");
  addEventListener("pageshow", e => { if (e.persisted) send("pageview"); });
  document.addEventListener("play", e => {
    if (e.target instanceof HTMLAudioElement && e.target.closest(".article-audio")) send("audio_play");
  }, true);
  document.addEventListener("click", e => {
    const link = e.target instanceof Element ? e.target.closest("a[href]") : null;
    if (!link) return;
    try {
      const host = new URL(link.href, location.href).hostname.toLowerCase();
      if (host === "kirill.co.uk" || host === "www.kirill.co.uk") send("headshot_click");
    } catch { /* Ignore invalid URLs */ }
  }, true);
  // Count completed directory searches without sending the text people entered.
  const search = document.querySelector("input#search");
  if (search) search.addEventListener("change", () => {
    if (search.value.trim()) send("site_search");
  });
})();

/* Optional GA4. Never contact Google before an affirmative choice. */
(() => {
  "use strict";
  if (location.pathname.startsWith("/statistics/") ||
      document.querySelector('meta[http-equiv="refresh"]')) return;

  const measurementId = "G-W865X008JS";
  const preference = "acting-uk-google-analytics";
  const lifetime = 180 * 86400000;
  const browserOptOut = navigator.globalPrivacyControl === true ||
    navigator.doNotTrack === "1" || window.doNotTrack === "1";
  let active = false;
  let loadTag;
  let fallbackChoice = null;
  function choice() {
    try {
      const saved = JSON.parse(localStorage.getItem(preference));
      return saved && saved.until > Date.now() ? saved.value : null;
    } catch { return fallbackChoice; }
  }
  function deleteCookies() {
    for (const name of document.cookie.split(";").map(part => part.split("=")[0].trim())) {
      if (name !== "_ga" && name !== "_ga_" + measurementId.slice(2)) continue;
      const expiry = name + "=; Max-Age=0; path=/";
      document.cookie = expiry;
      if (location.hostname === "actinguk.com" || location.hostname.endsWith(".actinguk.com")) {
        document.cookie = expiry + "; domain=actinguk.com";
      }
    }
  }
  function start() {
    if (active || browserOptOut) return;
    active = true;
    window["ga-disable-" + measurementId] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    const adsOff = { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied" };
    window.gtag("consent", "default", { ...adsOff, analytics_storage: "denied" });
    window.gtag("consent", "update", { ...adsOff, analytics_storage: "granted" });
    window.gtag("js", new Date());
    let referrer = "";
    try { referrer = document.referrer ? new URL(document.referrer).origin : ""; }
    catch { /* No valid referring URL */ }
    window.gtag("config", measurementId, {
      allow_google_signals: false,
      allow_ad_personalization_signals: false,
      page_location: location.origin + location.pathname,
      page_referrer: referrer
    });
    loadTag = document.createElement("script");
    loadTag.async = true;
    loadTag.src = "https://www.googletagmanager.com/gtag/js?id=" + measurementId;
    document.head.appendChild(loadTag);
  }
  function stop() {
    window["ga-disable-" + measurementId] = true;
    deleteCookies();
    if (!active) return;
    loadTag?.remove();
    location.reload();
  }
  if (browserOptOut) { stop(); return; }

  // Keep the prompt compact and non-modal; the Privacy page has permanent controls.
  let prompt;
  function showPrompt() {
    if (prompt) { prompt.hidden = false; return; }
    const style = document.createElement("style");
    style.textContent = [
      "#auk-ga-prompt{box-sizing:border-box;position:fixed;inset:auto max(12px,env(safe-area-inset-right)) max(12px,env(safe-area-inset-bottom)) auto;z-index:200;width:min(350px,calc(100% - 24px));padding:12px 14px;background:#f7faf9;color:#273534;border:1px solid #a3b9b8;border-radius:12px;box-shadow:0 2px 10px #18252520;font:14px/1.35 system-ui,sans-serif}",
      "#auk-ga-prompt[hidden]{display:none}",
      "#auk-ga-prompt h2{margin:0 0 4px;font:650 15px/1.3 system-ui,sans-serif}",
      "#auk-ga-prompt p{margin:0 0 8px}",
      "#auk-ga-prompt a{color:inherit;text-decoration:underline}",
      "#auk-ga-prompt .auk-ga-buttons{display:flex;flex-wrap:wrap;gap:8px}",
      "#auk-ga-prompt button{flex:1 1 auto;min-height:44px;padding:5px 10px;background:#e6eff0;border:1px solid #97aeac;border-radius:6px;color:#273534;cursor:pointer;font:600 14px/1.2 system-ui,sans-serif}",
      "#auk-ga-prompt :is(button,a):focus-visible{outline:2px solid #314f49;outline-offset:2px}"
    ].join("\n");
    document.head.appendChild(style);
    prompt = document.createElement("section");
    prompt.id = "auk-ga-prompt";
    prompt.setAttribute("aria-labelledby", "auk-ga-title");
    prompt.innerHTML = '<h2 id="auk-ga-title">Help us improve Acting UK</h2>' +
      '<p>Optional cookies from Google help us see which pages people use. <a href="/privacy/#google-analytics">Privacy</a></p>' +
      '<div class="auk-ga-buttons"><button type="button" data-ga4-choice="reject">No thanks</button>' +
      '<button type="button" data-ga4-choice="allow">Allow additional cookies</button></div>';
    prompt.addEventListener("click", saveChoice);
    document.body.appendChild(prompt);
  }
  const controls = document.getElementById("google-analytics-controls");
  let inPageChoice;
  function reconcile() {
    const current = inPageChoice ?? choice();
    if (current === "allow") start();
    else stop();
    if (!controls) {
      if (!current) showPrompt();
      else if (prompt) prompt.hidden = true;
      return;
    }
    controls.hidden = false;
    controls.querySelector("[data-ga4-status]").textContent =
      current === "allow" ? "Google Analytics is on in this browser." :
        "Google Analytics is off in this browser.";
    controls.querySelector('[data-ga4-choice="allow"]').disabled = current === "allow";
    controls.querySelector('[data-ga4-choice="reject"]').disabled = current !== "allow";
  }
  function saveChoice(event) {
    const selection = event.target.dataset.ga4Choice;
    if (selection !== "allow" && selection !== "reject") return;
    try {
      localStorage.setItem(preference, JSON.stringify({ value: selection, until: Date.now() + lifetime }));
      inPageChoice = undefined;
    } catch {
      // Without storage, do not offer consent that cannot be remembered or revoked.
      inPageChoice = "reject";
      try { localStorage.removeItem(preference); } catch {}
    }
    reconcile();
  }
  if (controls) controls.addEventListener("click", saveChoice);
  addEventListener("storage", event => {
    if (event.key === preference || event.key === null) reconcile();
  });
  addEventListener("pageshow", event => {
    if (event.persisted) reconcile();
  });
  reconcile();
})();
