/* Localized privacy page display only; consent always belongs to analytics.js. */
(() => {
 "use strict";
 const html = document.documentElement;
 const locale = html.lang.toLowerCase();
 if (!["de", "fr", "es", "ko", "zh-cn", "ja", "it", "uk"].includes(locale) || !/^\/(de|fr|es|ko|zh-cn|ja|it|uk)\/privacy\/(?:index\.html)?$/.test(location.pathname) ||
     !location.pathname.startsWith("/" + locale + "/")) return;
 const controls = document.getElementById("google-analytics-controls");
 if (!controls || !controls.querySelector("[data-ga4-status][role=status]")) return;
 const copy = (() => {
   try { return JSON.parse(controls.getAttribute("data-ga4-display-copy")); } catch { return null; }
 })();
 const original = {
   on:"Google Analytics is on in this browser.", off:"Google Analytics is off in this browser.",
   title:"Your cookie settings", close:"× Close", closeAria:"Close", settings:"Cookie settings",
   explanation:"These optional cookies from Google help us see which pages people use. The site works without them. ",
   more:"More information", preferences:"Manage consent preferences", performance:"Performance cookies ",
   confirm:"Confirm my choices", decline:"Continue without accepting", accept:"Accept all cookies",
   intro:"If you accept all cookies, we’ll use optional cookies from Google to see which pages people use. You can change your choice at any time in Cookie settings."
 };
 const keys = Object.keys(original);
 if (!copy || Object.keys(copy).length !== keys.length ||
    !keys.every(k => typeof copy[k] === "string" && copy[k].trim() && copy[k].length <= 300 &&
      !/[\u0000-\u001f\u007f]/.test(copy[k]) && copy[k] !== original[k])) return;
 const text = (el, key, nested = false) => {
   if (!el || (!nested && el.children.length)) return null;
   const nodes = Array.from(el.childNodes).filter(n => n.nodeType === 3);
   if (nodes.length !== 1 || (nodes[0].data !== original[key] && nodes[0].data !== copy[key])) return null;
   return () => { if (nodes[0].data !== copy[key]) nodes[0].data = copy[key]; };
 };
 const aria = (el,key) => {
   const value = el?.getAttribute("aria-label");
   if (value !== original[key] && value !== copy[key]) return null;
   return () => { if (value !== copy[key]) el.setAttribute("aria-label",copy[key]); };
 };
 const one = (parent, selector) => {
   const matches = parent.querySelectorAll(selector);
   return matches.length === 1 ? matches[0] : null;
 };
 function display() {
   const status = one(controls,"[data-ga4-status][role=status]");
   (text(status,"on") || text(status,"off"))?.();
   const footer = one(document,"footer");
   const priv = footer && one(footer,'a[data-au-privacy]');
   const opener = priv?.nextElementSibling;
   const privacyHref = priv?.getAttribute("href");
   const localized = privacyHref === "/" + locale + "/privacy/";
   if (localized && opener?.localName === "a" && opener.getAttribute("href") === privacyHref + "#google-analytics")
     text(opener,"settings")?.();
   const overlay = one(document,"body > #auk-ga-prompt[aria-labelledby=auk-ga-title]");
   if (!overlay) return;
   const back=one(overlay,"button[data-ga4-back]");
   const title=text(one(overlay,".auk-ga-titlebar > h2#auk-ga-title"),"title");
   let ops;
   if (back) {
     const info=one(overlay,".auk-ga-body > p > a");
     const checkbox=one(overlay,".auk-ga-body > label > input[type=checkbox]");
     const headings=overlay.querySelectorAll(".auk-ga-body > h3.auk-ga-preferences-title");
     if (!info || !localized || !checkbox || headings.length !== 2 ||
        info.getAttribute("href") !== privacyHref + "#google-analytics" ||
        info.parentNode.children.length !== 1 || checkbox.parentNode.children.length !== 1) return;
     ops=[title,text(back,"close"),aria(back,"closeAria"),text(headings[0],"settings"),
       text(info.parentNode,"explanation",true),text(info,"more"),text(headings[1],"preferences"),
       text(checkbox.parentNode,"performance",true),text(one(overlay,"button[data-ga4-save]"),"confirm")];
   } else {
     ops=[title,text(one(overlay,".auk-ga-body > p"),"intro"),text(one(overlay,'button[data-ga4-choice=reject]'),"decline"),
       text(one(overlay,"button[data-ga4-open]"),"settings"),text(one(overlay,'button[data-ga4-choice=allow]'),"accept")];
   }
   if (ops.every(Boolean)) ops.forEach(write=>write());
 }
 const observer = new MutationObserver(records => {
   if (records.some(({target:t,addedNodes}) =>
      (t.nodeType===1?t:t.parentElement)?.closest?.("#google-analytics-controls,#auk-ga-prompt,footer") ||
      Array.from(addedNodes).some(n=>n.id==="auk-ga-prompt"))) display();
 });
 observer.observe(document.body,{subtree:true,childList:true,characterData:true});
 display();
})();
