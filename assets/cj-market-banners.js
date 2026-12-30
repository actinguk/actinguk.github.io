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
        if(block.dataset.cjExpires && !(Date.now() < Date.parse(block.dataset.cjExpires)))continue;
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
          // Remove obsolete related callouts rather than displaying inert calls to action.
          for(const aside of document.querySelectorAll("main article aside.side, main aside.side"))aside.remove();
          for(const sec of document.querySelectorAll("main > section.section")){
            if(sec.querySelector(".links-grid"))sec.remove();
          }
          for(const a of document.querySelectorAll("main a[href]")){
            if(a.closest("nav,footer,header") || a.hasAttribute("hreflang"))continue;
            const para=a.parentElement;
            if(para?.tagName==="P" && para.textContent.trim()===a.textContent.trim() && a.getAttribute("href")?.startsWith("/")){
              para.remove();
            }else{
              a.replaceWith(...a.childNodes);
            }
          }
        }
        block.dataset.cjMarket=country;
        block.append(fragment);block.hidden=false;
      }
    }).catch(()=>{}).finally(()=>clearTimeout(timer));
})();
