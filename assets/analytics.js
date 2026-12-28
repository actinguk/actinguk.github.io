/* One shared, accessible site masthead across homepage, guides, directory,
   Journal, Industry News, London Fringe and all new editorial pages.
   This runs separately from tracking and respects analytics opt-outs. */
(() => {
  "use strict";
  const install = () => {
    const existing = document.querySelector("body > header") || document.querySelector("header");
    if (!existing || !existing.querySelector("nav") || document.getElementById("acting-uk-header")) return;

    const destinations = [
      ["Calendar", "/guides/actor-calendar/"],
      ["Training", "/training/"],
      ["Agents", "/agents/"],
      ["Casting", "/casting/"],
      ["Jobs", "/casting-opportunities/"],
      ["Voice acting", "/voice-acting-jobs/"],
      ["Coaches", "/coaches.html"],
      ["Guides", "/guides/"],
      ["Journal", "/journal.html"],
      ["News", "/news/"],
      ["London Fringe", "/london-fringe-theatre/"]
    ];
    const style = document.createElement("style");
    style.id = "acting-uk-navigation-style";
    style.textContent = [
      "#acting-uk-header{position:sticky!important;top:0!important;z-index:100!important;background:#E6EFF0!important;backdrop-filter:blur(12px);border-bottom:1px solid transparent;color:#20211d;}",
      "#acting-uk-header *,#acting-uk-header *::before,#acting-uk-header *::after{box-sizing:border-box;}",
      "#acting-uk-header .auk-masthead{width:100%;max-width:1260px;margin:0 auto;padding-inline:var(--site-gutter,48px);min-height:0;padding-block:14.2px 7px;display:flex;align-items:center;justify-content:space-between;gap:20px;position:relative;}",
      "#acting-uk-header .auk-logo{flex:none;white-space:nowrap;text-decoration:none;color:#193548;font:900 23px/1.2 Arial,Helvetica,sans-serif;letter-spacing:-.1em;display:inline-block;inline-size:106.6px;block-size:80.6px;overflow:hidden;text-indent:-1000em;font-size:0;background:url('/assets/acting-uk-logo-transparent-20261204.webp') center / contain no-repeat;border-radius:5px;}",
      "#acting-uk-header .language-chip{order:1;}",
      "#acting-uk-header .auk-logo span{color:#777b65;letter-spacing:-.08em;}",
      "#acting-uk-header .auk-links{display:flex;align-items:center;justify-content:flex-end;flex-wrap:wrap;gap:7px clamp(9px,1.4vw,18px);min-width:0;margin-left:auto;}",
      "#acting-uk-header .auk-links a{color:#193548!important;text-decoration:none;white-space:nowrap;font:700 13px/1.5 Arial,Helvetica,sans-serif;letter-spacing:0;}",
      // Wrap whole nav items inside the space between logo and language control.
      "#acting-uk-header .auk-links a{flex:0 0 auto;max-inline-size:100%;white-space:normal;overflow-wrap:anywhere;}",
      "#acting-uk-header .auk-links a:hover,#acting-uk-header .auk-links a[aria-current]{text-decoration:underline;text-decoration-color:#193548!important;text-decoration-thickness:2px;text-underline-offset:5px;}",
      "#acting-uk-header a:focus-visible,#acting-uk-header button:focus-visible{outline:3px solid #879a20;outline-offset:3px;}",
      "#acting-uk-header .auk-toggle{display:none;border:0;background:transparent;color:#193548!important;cursor:pointer;width:44px;height:44px;flex:none;align-items:center;justify-content:center;padding:0;font:26px/1 Arial,Helvetica,sans-serif;}",
      "@media(max-width:1060px){",
      "  #acting-uk-header .auk-toggle{display:flex;order:2;}",
      "  #acting-uk-header .auk-links{display:none;position:absolute;left:var(--site-gutter,24px);right:var(--site-gutter,24px);top:100%;background:#f5f2eb;border:1px solid #d9d7ce;box-shadow:0 12px 20px rgba(0,0,0,.12);padding:9px 12px;z-index:101;flex-direction:column;flex-wrap:nowrap;align-items:stretch;gap:0;max-height:calc(100vh - 95px);overflow-y:auto;}",
      "  #acting-uk-header .auk-links.is-open{display:flex;}",
      "  #acting-uk-header .auk-links a{display:flex;align-items:center;min-height:44px;padding:8px 10px;white-space:normal;}",
      "}",
      "@media(max-width:950px){#acting-uk-header .auk-masthead{padding-inline:var(--site-gutter,24px);}}",
      "@media(max-width:650px){#acting-uk-header .auk-masthead{padding-inline:var(--site-gutter,17px);}#acting-uk-header .auk-links{left:var(--site-gutter,17px);right:var(--site-gutter,17px);}}",
      "body:has(.call-sheet) #acting-uk-header .auk-masthead{padding-block:11.8px 3px;}",
      "@media(max-width:650px){#acting-uk-header .auk-logo{inline-size:91px;block-size:68.9px;}#acting-uk-header .auk-masthead{padding-block:13.6px 6px;}body:has(.call-sheet) #acting-uk-header .auk-masthead{padding-block:12.1px 3.5px;}}",
      "@media (forced-colors: active), print {#acting-uk-header .auk-logo{inline-size:auto;block-size:auto;overflow:visible;text-indent:0;font-size:23px;background:none;}}",
      "@media(prefers-reduced-motion:reduce){#acting-uk-header *{scroll-behavior:auto!important;}}"
    ].join("\n");
    document.head.appendChild(style);

    const masthead = document.createElement("header");
    masthead.id = "acting-uk-header";
    // Select the current section by URL, including deep links and article pages.
    const pathname = location.pathname.replace(/^\/(?:de|fr|es|ko|zh-cn|ja|it|uk)(?=\/)/, "").replace(/\/index\.html$/, "/");
    const section = [
      [/^\/(?:resources\/)?training(?:\/|\.html$|$)/, "Training"],
      [/^\/(?:resources\/)?agents(?:\/|\.html$|$)/, "Agents"],
      [/^\/casting-opportunities(?:\/|$)/, "Jobs"],
      [/^\/voice-acting-jobs(?:\/|$)/, "Voice acting"],
      [/^\/(?:resources\/)?casting(?:\/|\.html$|$)/, "Casting"],
      [/^\/(?:resources\/)?coaches(?:\/|\.html$|$)/, "Coaches"],
      [/^\/guides\/actor-calendar(?:\/|$)/, "Calendar"],
      [/^\/(?:guides|headshots)(?:\/|\.html$|$)/, "Guides"],
      [/^\/journal(?:\/|\.html$|$)/, "Journal"],
      [/^\/news(?:\/|\.html$|$)/, "News"],
      [/^\/london-fringe-theatre(?:\/|$)/, "London Fringe"]
    ].find(([pattern]) => pattern.test(pathname))?.[1];
    const ukrainian = document.documentElement.lang === "uk";
    const localized = ukrainian ? {
      Calendar:"Календар", Training:"Навчання", Agents:"Агенції", Casting:"Кастинги", Jobs:"Робота",
      Coaches:"Викладачі", Guides:"Посібники", Journal:"Журнал", News:"Новини", "London Fringe":"Незалежний театр Лондона"
    } : {};
    let edition = {};
    try { edition = JSON.parse(document.documentElement.dataset.auEdition || "{}"); } catch {}
    const editionHref = path => edition.routes?.[path] || path;
    const anchors = destinations.map(([label, path]) => {
      const current = label === section;
      const exact = pathname === path;
      return '<a href="' + editionHref(path) + '"' + (current ? ' aria-current="' + (exact ? "page" : "location") + '"' : "") + ">" + (edition.labels?.[label] || localized[label] || label) + "</a>";
    }).join("");
    masthead.innerHTML =
      '<div class="auk-masthead">' +
        '<a class="auk-logo" href="' + editionHref("/") + '" aria-label="' + (edition.routes ? "Acting UK" : "Acting UK homepage") + '">Acting<span> UK</span></a>' +
        '<button type="button" class="auk-toggle" aria-label="Open navigation" aria-controls="acting-uk-menu-links" aria-expanded="false">☰</button>' +
        '<nav class="auk-links" id="acting-uk-menu-links" aria-label="Main navigation">' + anchors + '</nav>' +
      '</div>';
    const languageControl = existing.querySelector(".language-chip");
    if (languageControl) masthead.querySelector(".auk-masthead").appendChild(languageControl);
    existing.replaceWith(masthead);

    const menu = masthead.querySelector(".auk-links");
    const toggle = masthead.querySelector(".auk-toggle");
    if (ukrainian) { menu.setAttribute("aria-label", "Головне меню"); toggle.setAttribute("aria-label", "Відкрити меню"); }
    const compactHeader = window.matchMedia?.("(max-width: 1060px)");
    const placeLanguage = () => {
      if (!languageControl) return;
      if (compactHeader?.matches) toggle.before(languageControl);
      else masthead.querySelector(".auk-masthead").appendChild(languageControl);
    };
    placeLanguage();
    compactHeader?.addEventListener("change", placeLanguage);
    const closeMenu = () => {
      menu.classList.remove("is-open");
      toggle.setAttribute("aria-expanded", "false");
      toggle.setAttribute("aria-label", ukrainian ? "Відкрити меню" : "Open navigation");
    };
    languageControl?.addEventListener("toggle", () => { if (languageControl.open) closeMenu(); });
    toggle.addEventListener("click", () => {
      if (languageControl) languageControl.open = false;
      const expanded = menu.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(expanded));
      toggle.setAttribute("aria-label", expanded ? (ukrainian ? "Закрити меню" : "Close navigation") : (ukrainian ? "Відкрити меню" : "Open navigation"));
    });
    menu.addEventListener("click", event => {
      if (event.target.closest("a")) closeMenu();
    });
    masthead.addEventListener("focusout", event => {
      if (event.relatedTarget && !masthead.contains(event.relatedTarget)) closeMenu();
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
  const optout = "acting-uk-private-statistics-off";
  const disabled = () => { try { return localStorage.getItem(optout) === "1"; } catch { return false; } };
  const controls = document.getElementById?.("private-statistics-controls");
  if (controls) {
    const update = () => {
      const off = disabled() || navigator.globalPrivacyControl === true || navigator.doNotTrack === "1" || window.doNotTrack === "1";
      controls.querySelector("[data-private-statistics-off]").disabled = off;
      controls.querySelector("[data-private-statistics-on]").disabled = !off;
    };
    controls.addEventListener("click", e => {
      if (!e.target.matches("[data-private-statistics-off], [data-private-statistics-on]")) return;
      try { if (e.target.hasAttribute("data-private-statistics-off")) localStorage.setItem(optout,"1"); else localStorage.removeItem(optout); } catch { return; }
      update();
    });
    update();
  }
  const optedOut = () => disabled() || navigator.webdriver === true || navigator.globalPrivacyControl === true || navigator.doNotTrack === "1" || window.doNotTrack === "1";
  if (optedOut()) return;
  if (location.pathname.startsWith("/statistics/")) return;
  if (document.querySelector('meta[http-equiv="refresh"]')) return;
  if (new URL(location.href).searchParams.get("au_analytics_test") === "1") return;
  const endpoint = "https://actinguk-analytics.actinguk.workers.dev/collect";
  const path = location.pathname;
  const ref = (() => {
    try { return document.referrer ? new URL(document.referrer).origin : ""; }
    catch { return ""; }
  })();
  function send(type, detail = "") {
    if (optedOut()) return;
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
  const trackHeadshot = e => {
    if (!e.isTrusted || (e.type === "auxclick" && e.button !== 1)) return;
    const link = e.target instanceof Element ? e.target.closest("a[href]") : null;
    if (!link) return;
    try {
      const target = new URL(link.href, location.href);
      if ((target.hostname === "kirill.co.uk" || target.hostname === "www.kirill.co.uk") && target.protocol === "https:") {
        const known = ["/","/faq","/headshot-prices"].includes(target.pathname);
        send("headshot_click", known ? target.pathname : "Unknown / other");
      }
    } catch { /* Ignore invalid URLs */ }
  };
  document.addEventListener("click",trackHeadshot,true);
  document.addEventListener("auxclick",trackHeadshot,true);
  // Count impressions of the home portrait feature (not the editorial guide).
  const homeRoute = /^\/(?:index\.html|(?:de|fr|es|ko|zh-cn|ja|it|uk)\/(?:index\.html)?)?$/;
  const portrait = homeRoute.test(path) ? document.querySelector(".portrait-feature") : null;
  const portraitLinks = portrait ? Array.from(portrait.querySelectorAll("a[href]"))
    .filter(a => /^(?:www\.)?kirill\.co\.uk$/.test(a.hostname)) : [];
  if (portraitLinks.length) {
    let seen = false, clicked = false, observer;
    const show = () => {
      if (seen) return;
      seen = true;
      send("home_portrait_impression");
      observer?.disconnect();
    };
    const targets = portraitLinks.flatMap(a => [a.querySelector("img") || a]);
    if ("IntersectionObserver" in window) {
      observer = new IntersectionObserver(entries => {
        if (document.visibilityState === "visible" &&
            entries.some(e => e.isIntersecting && e.intersectionRatio >= 0.5)) show();
      }, { threshold: 0.5 });
      const observe = () => targets.forEach(t => observer.observe(t));
      observe();
      if (document.visibilityState !== "visible") {
        document.addEventListener("visibilitychange", function onVisible() {
          if (document.visibilityState !== "visible") return;
          document.removeEventListener("visibilitychange", onVisible);
          if (!seen) { observer.disconnect(); observe(); }
        });
      }
    }
    const clickPortrait = event => {
      if (!event.isTrusted || (event.type === "auxclick" && event.button !== 1) || clicked) return;
      const link = event.target instanceof Element ? event.target.closest("a[href]") : null;
      if (!portraitLinks.includes(link)) return;
      show(); // A genuine keyboard or pointer activation also demonstrates exposure.
      clicked = true;
      send("home_portrait_click");
    };
    document.addEventListener("click", clickPortrait, true);
    document.addEventListener("auxclick", clickPortrait, true);
  }

  // Internal navigation intent, not a claim that the target fully loaded.
  const localPrefix = /^\/(?:de|fr|es|ko|zh-cn|ja|it|uk)(?=\/)/;
  const localHost = /^(?:www\.)?actinguk\.com$/;
  const sectionPaths = new Map([["/casting-opportunities/", "jobs"], ["/guides/actor-calendar/", "actor-calendar"], ["/london-fringe-theatre/calendar/", "fringe-calendar"]]);
  const targetSeen = new Set();
  const trackNavigation = event => {
    if (!event.isTrusted || (event.type === "auxclick" && event.button !== 1)) return;
    const link = event.target instanceof Element ? event.target.closest("a[href]") : null;
    if (!link?.href) return;
    try {
      const dest = new URL(link.href, location.href);
      if (!localHost.test(dest.hostname) || !/^https?:$/.test(dest.protocol)) return;
      const canonical = pathname => pathname.replace(localPrefix, "").replace(/(?:index\.html)?\/?$/, "/");
      const target = sectionPaths.get(canonical(dest.pathname));
      if (!target || canonical(path) === canonical(dest.pathname) || targetSeen.has(target)) return;
      targetSeen.add(target);
      send("section_navigation", target);
    } catch { /* Invalid link */ }
  };
  document.addEventListener("click", trackNavigation, true);
  document.addEventListener("auxclick", trackNavigation, true);

  // Count this guide only; never count placeholders, the home feature, or unrelated links.
  const guidePath = /^(?:\/(?:de|fr|es|ko|zh-cn|ja|it|uk))?\/journal\/acting-headshots-london\.html$/;
  const galleryLinks = guidePath.test(path)
    ? Array.from(document.querySelectorAll(".portfolio-preview .portfolio-grid a[href]"))
        .filter(link => link.querySelector("img") && /^(?:www\.)?kirill\.co\.uk$/.test(link.hostname))
    : [];
  if (galleryLinks.length) {
    send("headshot_guide_view");
    let shown = false;
    let photoClicked = false;
    let observer;
    const showGallery = () => {
      if (shown) return;
      shown = true;
      send("headshot_gallery_view");
      observer?.disconnect();
    };
    if ("IntersectionObserver" in window) {
      observer = new IntersectionObserver(entries => {
        if (document.visibilityState === "visible" && entries.some(e => e.isIntersecting && e.intersectionRatio >= 0.5)) showGallery();
      }, { threshold: 0.5 });
      const images = galleryLinks.map(link => link.querySelector("img"));
      for (const image of images) observer.observe(image);
      // A prerendered/hidden tab doesn't count an impression until visited.
      if (document.visibilityState !== "visible") document.addEventListener("visibilitychange", function startVisibleGallery() {
        if (document.visibilityState !== "visible") return;
        document.removeEventListener("visibilitychange", startVisibleGallery);
        if (!shown) for (const image of images) {
          observer.unobserve(image);
          observer.observe(image);
        }
      });
    }
    const selected = new Set();
    const trackGuideAction = event => {
      if (!event.isTrusted || (event.type === "auxclick" && event.button !== 1)) return;
      const link = event.target instanceof Element ? event.target.closest("a[href]") : null;
      if (!link || !/^(?:www\.)?kirill\.co\.uk$/.test(link.hostname)) return;
      if (galleryLinks.includes(link)) {
        if (photoClicked) return;
        // A genuine activation is itself evidence of exposure, including keyboard activation.
        showGallery();
        photoClicked = true;
        send("headshot_gallery_click");
        return;
      }
      const type = link.dataset.headshotLink;
      if (!["prices", "portfolio"].includes(type) || selected.has(type)) return;
      selected.add(type);
      send(type === "prices" ? "headshot_price_click" : "headshot_portfolio_click");
    };
    document.addEventListener("click", trackGuideAction, true);
    document.addEventListener("auxclick", trackGuideAction, true);
  }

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

  // Both views use the same compact panel, with a one-click decline on the first view.
  let prompt;
  let settingsOpener;
  const previouslyInteractive = new Set();
  function setExpanded(expanded) {
    if (!prompt) return;
    prompt.classList.toggle("auk-ga-expanded", expanded);
    if (expanded) {
      prompt.setAttribute("role", "dialog");
      prompt.setAttribute("aria-modal", "true");
      for (const child of document.body.children) {
        if (child === prompt || child.inert) continue;
        previouslyInteractive.add(child);
        child.inert = true;
      }
    } else {
      prompt.removeAttribute("role");
      prompt.removeAttribute("aria-modal");
      for (const child of previouslyInteractive) child.inert = false;
      previouslyInteractive.clear();
    }
  }
  function hidePrompt() {
    if (!prompt) return;
    setExpanded(false);
    prompt.hidden = true;
  }
  function ensurePrompt() {
    if (prompt) return;
    const style = document.createElement("style");
    style.textContent = [
      "#auk-ga-prompt{box-sizing:border-box;position:fixed;inset:auto max(12px,env(safe-area-inset-right)) max(12px,env(safe-area-inset-bottom)) auto;z-index:200;width:min(450px,calc(100% - 24px));max-height:85vh;max-height:85dvh;overflow:auto;background:#fff;color:#181818;border:1px solid #242424;box-shadow:0 4px 15px #20272720;font:15px/1.45 system-ui,sans-serif}",
      "#auk-ga-prompt.auk-ga-expanded{inset:50% auto auto 50%;transform:translate(-50%,-50%);width:min(540px,calc(100% - 24px));box-shadow:0 0 0 100vmax #0005}",
      "@media(max-width:600px){#auk-ga-prompt{inset:auto 0 0;width:100%;border-inline:0;border-bottom:0;padding-bottom:env(safe-area-inset-bottom);box-shadow:0 0 0 100vmax #0005}#auk-ga-prompt.auk-ga-expanded{inset:0;transform:none;width:100%;max-height:none;border:0;display:flex;flex-direction:column}#auk-ga-prompt.auk-ga-expanded .auk-ga-body{flex:1;display:flex;flex-direction:column}#auk-ga-prompt.auk-ga-expanded .auk-ga-save{margin-top:auto}}",
      "#auk-ga-prompt[hidden]{display:none!important}",
      "#auk-ga-prompt .auk-ga-titlebar{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:10px 16px;border-bottom:1px solid #242424;min-height:48px;box-sizing:border-box}",
      "#auk-ga-prompt h2{margin:0;font:500 14px/1.3 system-ui,sans-serif;letter-spacing:.065em;text-transform:uppercase}",
      "#auk-ga-prompt .auk-ga-body{padding:15px 16px 16px}",
      "#auk-ga-prompt p{margin:0 0 14px}",
      "#auk-ga-prompt a{color:inherit;text-decoration:underline}",
      "#auk-ga-prompt button{min-height:44px;padding:5px 10px;background:#171717;border:1px solid #171717;color:#fff;cursor:pointer;font:500 14px/1.2 system-ui,sans-serif}",
      "#auk-ga-prompt button.auk-ga-link{min-height:44px;border:0;padding-inline:0;background:transparent;color:#181818;text-decoration:underline}",
      "#auk-ga-prompt .auk-ga-settings,#auk-ga-prompt .auk-ga-save{width:100%;background:#fff;color:#181818}",
      "#auk-ga-prompt button.auk-ga-decline{display:block;width:fit-content;min-height:44px;padding:0;margin:0 0 10px;background:transparent;color:#123384;border:0;text-align:left;text-decoration:underline;font:inherit}",
      "#auk-ga-prompt .auk-ga-accept{width:100%;letter-spacing:.045em;text-transform:uppercase}",
      "#auk-ga-prompt .auk-ga-settings{margin-bottom:8px;text-decoration:underline;letter-spacing:.045em;text-transform:uppercase}",
      "#auk-ga-prompt .auk-ga-preferences-title{margin:18px 0 10px;font:500 19px/1.3 system-ui,sans-serif}",
      "#auk-ga-prompt .auk-ga-save{margin-top:12px;letter-spacing:.045em;text-transform:uppercase}",
      "#auk-ga-prompt label{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:44px;padding:5px 0;border-block:1px solid #c5caca;cursor:pointer}",
      "#auk-ga-prompt input[type=checkbox]{width:20px;height:20px;accent-color:#4d5c5b}",
      "#auk-ga-prompt :is(button,a,input):focus-visible{outline:2px solid #314f49;outline-offset:2px}"
    ].join("\n");
    document.head.appendChild(style);
    prompt = document.createElement("section");
    prompt.id = "auk-ga-prompt";
    prompt.setAttribute("aria-labelledby", "auk-ga-title");
    prompt.addEventListener("click", event => {
      if (event.target.dataset.ga4Open !== undefined) {
        settingsOpener = event.target;
        showPrompt(true);
      } else if (event.target.dataset.ga4Back !== undefined) {
        closeSettings();
      } else if (event.target.dataset.ga4Save !== undefined) {
        applyChoice(prompt.querySelector("input").checked ? "allow" : "reject");
      } else {
        saveChoice(event);
      }
    });
    prompt.addEventListener("keydown", event => {
      if (!prompt.classList.contains("auk-ga-expanded")) return;
      if (event.key === "Escape") {
        event.preventDefault();
        closeSettings();
      }
      if (event.key === "Tab") {
        const items = prompt.querySelectorAll("a[href], button:not([disabled]), input:not([disabled])");
        const first = items[0], last = items[items.length - 1];
        const focused = document.activeElement;
        if (event.shiftKey && (focused === first || focused === prompt.querySelector("h2"))) {
          event.preventDefault();
          last?.focus();
        } else if (!event.shiftKey && focused === last) {
          event.preventDefault();
          first?.focus();
        }
      }
    });
    document.body.appendChild(prompt);
  }
  function closeSettings() {
    const opener = settingsOpener;
    settingsOpener = null;
    if (!(inPageChoice ?? choice()) && !controls) {
      showPrompt();
      prompt.querySelector("[data-ga4-open]").focus({ preventScroll: true });
    } else {
      hidePrompt();
      if (opener?.isConnected) opener.focus({ preventScroll: true });
    }
  }
  function showPrompt(settings = false) {
    ensurePrompt();
    setExpanded(settings);
    prompt.innerHTML = settings
      ? '<div class="auk-ga-titlebar"><h2 id="auk-ga-title" tabindex="-1">Your cookie settings</h2>' +
        '<button type="button" class="auk-ga-link" data-ga4-back aria-label="Close">× Close</button></div>' +
        '<div class="auk-ga-body"><h3 class="auk-ga-preferences-title">Cookie settings</h3><p>These optional cookies from Google help us see which pages people use. ' +
        'The site works without them. <a href="/privacy/#google-analytics">More information</a></p>' +
        '<h3 class="auk-ga-preferences-title">Manage consent preferences</h3>' +
        '<label>Performance cookies <input type="checkbox"></label>' +
        '<button type="button" class="auk-ga-save" data-ga4-save>Confirm my choices</button></div>'
      : '<div class="auk-ga-titlebar"><h2 id="auk-ga-title">Your cookie settings</h2></div>' +
        '<div class="auk-ga-body"><p>If you accept all cookies, we’ll use optional cookies from Google to see which pages people use. ' +
        'You can change your choice at any time in Cookie settings.</p>' +
        '<button type="button" class="auk-ga-decline" data-ga4-choice="reject">Continue without accepting</button>' +
        '<button type="button" class="auk-ga-settings" data-ga4-open>Cookie settings</button>' +
        '<button type="button" class="auk-ga-accept" data-ga4-choice="allow">Accept all cookies</button></div>';
    const info = prompt.querySelector('a[href="/privacy/#google-analytics"]');
    const localPrivacy = document.querySelector('a[data-au-privacy]')?.getAttribute("href");
    if (info && localPrivacy) info.href = localPrivacy + "#google-analytics";
    prompt.hidden = false;
    if (settings) {
      prompt.querySelector("input").checked = (inPageChoice ?? choice()) === "allow";
      prompt.querySelector("h2").focus({ preventScroll: true });
    }
  }
  const footer = document.querySelector("footer");
  const privacyLink = footer?.querySelector('a[href="/privacy/"], a[href="/privacy"], a[data-au-privacy]');
  if (privacyLink) {
    const link = document.createElement("a");
    link.href = (privacyLink.getAttribute("href") || "/privacy/") + "#google-analytics";
    link.textContent = "Cookie settings";
    link.addEventListener("click", event => {
      if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      event.preventDefault();
      settingsOpener = link;
      showPrompt(true);
    });
    privacyLink.after(document.createTextNode(" · "), link);
  }
  const controls = document.getElementById("google-analytics-controls");
  let inPageChoice;
  // Count genuine affiliate CTA activations only after analytics opt-in.
  const trackAffiliate = event => {
    if (!event.isTrusted || navigator.webdriver === true || !active ||
        (inPageChoice ?? choice()) !== "allow" ||
        (event.type === "auxclick" && event.button !== 1)) return;
    const link = event.target instanceof Element ? event.target.closest("a[data-affiliate]") : null;
    if (!link || link.getAttribute("href") !== "https://www.anrdoezrs.net/click-101970860-17262576" ||
        link.dataset.affiliate !== "nordpass" || link.dataset.placement !== "article-inline") return;
    if (!/^\/(?:de\/|fr\/|es\/|it\/|ko\/|ja\/|zh-cn\/|uk\/)?guides\/protect-your-online-identity-as-an-actor\.html$/.test(location.pathname)) return;
    window.gtag?.("event", "affiliate_click", {
      advertiser: "nordpass", placement: "article-inline", language: document.documentElement.lang
    });
  };
  document.addEventListener("click", trackAffiliate, true);
  document.addEventListener("auxclick", trackAffiliate, true);
  function reconcile() {
    const current = inPageChoice ?? choice();
    if (current === "allow") start();
    else stop();
    if (!controls) {
      if (!current) showPrompt();
      else hidePrompt();
      return;
    }
    hidePrompt();
    controls.hidden = false;
    controls.querySelector("[data-ga4-status]").textContent =
      current === "allow" ? "Google Analytics is on in this browser." :
        "Google Analytics is off in this browser.";
    controls.querySelector('[data-ga4-choice="allow"]').disabled = current === "allow";
    controls.querySelector('[data-ga4-choice="reject"]').disabled = current !== "allow";
  }
  function saveChoice(event) {
    applyChoice(event.target.dataset.ga4Choice);
  }
  function applyChoice(selection) {
    if (selection !== "allow" && selection !== "reject") return;
    const opener = settingsOpener;
    settingsOpener = null;
    try {
      localStorage.setItem(preference, JSON.stringify({ value: selection, until: Date.now() + lifetime }));
      inPageChoice = undefined;
    } catch {
      // Without storage, do not offer consent that cannot be remembered or revoked.
      inPageChoice = "reject";
      try { localStorage.removeItem(preference); } catch {}
    }
    reconcile();
    if (opener?.isConnected) opener.focus({ preventScroll: true });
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
