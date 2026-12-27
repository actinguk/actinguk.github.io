(() => {
  "use strict";
  const blocks = [...document.querySelectorAll("[data-cj-market-banner]")];
  if (!blocks.length || navigator.globalPrivacyControl === true || navigator.doNotTrack === "1" || window.doNotTrack === "1") return;
  // Country eligibility only; no cookies, storage, identifiers, query parameters or CJ request.
  const origin = "https://actinguk-analytics.actinguk.workers.dev/cdn-cgi/trace";
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4000);
  fetch(origin,{mode:"cors",credentials:"omit",cache:"no-store",referrerPolicy:"no-referrer",signal:controller.signal})
    .then(r=>{if(!r.ok)throw Error("country unavailable");return r.text();})
    .then(text=>{
      const match = text.match(/^loc=([A-Z]{2})\r?$/m);
      if(!match)return;
      const country=match[1];
      for(const block of blocks){
        if(!block.dataset.cjCountries.split(",").includes(country))continue;
        const template=block.querySelector("template"), fragment=template?.content.cloneNode(true);
        const link=fragment?.querySelector("a[data-cj-href]");
        if(!link || !fragment)continue;
        link.href=link.dataset.cjHref;
        link.dataset.affiliate=block.dataset.cjMarketBanner;
        link.dataset.placement=block.dataset.cjPlacement;
        link.dataset.market=country;
        // Keep essential directory/form links; remove distracting extra click targets
        // only from an editorial article actually displaying an eligible banner.
        if(block.dataset.cjMode==="article"){
          for(const a of document.querySelectorAll("main a[href]")){
            if(a.closest("nav,footer,header") || a.hasAttribute("hreflang"))continue;
            a.replaceWith(...a.childNodes);
          }
        }
        block.dataset.cjMarket=country;
        block.append(fragment);block.hidden=false;
      }
    }).catch(()=>{}).finally(()=>clearTimeout(timer));
})();
