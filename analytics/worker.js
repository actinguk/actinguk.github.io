import { DASHBOARD, LOGIN, STYLES, CLIENT } from "./dashboard.js";

// Acting UK analytics: no third-party tracker, persistent visitor ID or advertising.
const ALLOWED = new Set(["https://actinguk.com","https://www.actinguk.com","https://actinguk.github.io"]);
const HEADSHOT_GUIDE = "/journal/acting-headshots-london.html";
const HEADSHOT_GUIDE_PATH = /^(?:\/(?:de|fr|es|ko|zh-cn|ja|it|uk))?\/journal\/acting-headshots-london\.html$/;
const HEADSHOT_EVENTS = ["headshot_guide_view","headshot_gallery_view","headshot_gallery_click","headshot_price_click","headshot_portfolio_click"];
const HOME_ROUTE = /^\/(?:index\.html|(?:de|fr|es|ko|zh-cn|ja|it|uk)\/(?:index\.html)?)?$/;
const HOME_EVENTS = ["home_portrait_impression","home_portrait_click"];
const SECTION_TARGETS = new Set(["jobs","actor-calendar","fringe-calendar"]);
const MAX_CSV = 200000;
const DAY_MS = 86400000;
const REFERRAL_LOG_DAYS = 7;
const REFERRAL_LOG_LIMIT = 250;
const SESSION_MS = 12 * 60 * 60 * 1000;
const encoder = new TextEncoder();

function respond(body, status = 200, type = "text/html; charset=utf-8", extras = {}) {
  return new Response(status === 204 || status === 304 ? null : body, {status, headers: {
    "Content-Type": type,
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Strict-Transport-Security": "max-age=31536000",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": "default-src 'none'; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'self'; style-src 'self'; script-src 'self'; connect-src 'self'",
    ...extras
  }});
}
function json(data, status = 200) { return respond(JSON.stringify(data), status, "application/json; charset=utf-8"); }
function code(s) { return String(s || "").slice(0, 180); }
function toBase64(bytes) {
  let str = "";
  for (const b of bytes) str += String.fromCharCode(b);
  return btoa(str).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
function fromBase64(str) {
  const normalized = str.replace(/-/g, "+").replace(/_/g, "/");
  return Uint8Array.from(atob(normalized.padEnd(Math.ceil(normalized.length / 4) * 4, "=")), c => c.charCodeAt(0));
}
async function hmac(secret, value) {
  const key = await crypto.subtle.importKey("raw", encoder.encode(secret), {name:"HMAC", hash:"SHA-256"}, false, ["sign"]);
  return new Uint8Array(await crypto.subtle.sign("HMAC", key, encoder.encode(value)));
}
function equal(a, b) {
  const aa = encoder.encode(a), bb = encoder.encode(b);
  let diff = aa.length ^ bb.length;
  for (let i=0; i<Math.max(aa.length,bb.length); i++) diff |= (aa[i] || 0) ^ (bb[i] || 0);
  return diff === 0;
}
class RequestError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}
async function readText(request, limit, media) {
  const type=(request.headers.get("Content-Type")||"").split(";")[0].trim().toLowerCase();
  if(!media.includes(type)) throw new RequestError(415,"Unsupported media type");
  if(Number(request.headers.get("Content-Length")||0)>limit) throw new RequestError(413,"Request too large");
  const reader=request.body?.getReader();
  if(!reader) return "";
  const decoder=new TextDecoder("utf-8",{fatal:true,ignoreBOM:false});
  let size=0, text="";
  try {
    while(true){
      const {value,done}=await reader.read();
      if(done) break;
      size+=value.byteLength;
      if(size>limit) throw new RequestError(413,"Request too large");
      text+=decoder.decode(value,{stream:true});
    }
    return text+decoder.decode();
  } catch(error) {
    await reader.cancel().catch(()=>{});
    if(error instanceof RequestError) throw error;
    throw new RequestError(400,"Invalid request body");
  } finally { reader.releaseLock(); }
}
async function ipKey(request,env,scope){
  return toBase64(await hmac(env.HASH_SECRET,scope+":"+(request.headers.get("CF-Connecting-IP")||"unknown")));
}
// One atomic counter update per admitted request; over-limit requests do not extend the window.
async function allowAttempt(env,key,now,windowMs,cap){
  const row=await env.DB.prepare(`INSERT INTO au_login_attempts(key,failures,window_start,blocked_until) VALUES (?,1,?,0)
    ON CONFLICT(key) DO UPDATE SET
      failures=CASE WHEN window_start <= ? THEN 1 ELSE failures+1 END,
      window_start=CASE WHEN window_start <= ? THEN excluded.window_start ELSE window_start END
    WHERE window_start <= ? OR failures < ?
    RETURNING failures`).bind(key,now,now-windowMs,now-windowMs,now-windowMs,cap).first();
  return !!row;
}
function usable(env){
  return !!(env.DB && env.HASH_SECRET && env.SESSION_SECRET &&
    (env.ADMIN_PASSWORD_VERIFIER || env.ADMIN_PASSWORD));
}
async function verifyPassword(password,env){
  // Transitional fallback only when the verifier is absent. Never fall back from a configured verifier.
  if(!env.ADMIN_PASSWORD_VERIFIER) return equal(password,env.ADMIN_PASSWORD);
  const [version,salt,digest,...rest]=env.ADMIN_PASSWORD_VERIFIER.split("$");
  if(version!=="pbkdf2-v1" || rest.length || !/^[A-Za-z0-9_-]{22}$/.test(salt||"") ||
    !/^[A-Za-z0-9_-]{43}$/.test(digest||"")) return false;
  const peppered=await hmac(env.SESSION_SECRET,password);
  const key=await crypto.subtle.importKey("raw",peppered,"PBKDF2",false,["deriveBits"]);
  const bits=await crypto.subtle.deriveBits({name:"PBKDF2",salt:fromBase64(salt),iterations:100000,hash:"SHA-256"},key,256);
  return equal(toBase64(new Uint8Array(bits)),digest);
}
async function visitorKey(request, env, day) {
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const agent = request.headers.get("User-Agent") || "unknown";
  return toBase64(await hmac(env.HASH_SECRET, "v1:" + day + ":" + ip + ":" + agent));
}
async function session(request, env) {
  const match = (request.headers.get("Cookie") || "").match(/(?:^|;\s*)au_session=([^;]+)/);
  if (!match || match[1].length > 512) return false;
  const parts = match[1].split(".");
  if (parts.length !== 2) return false;
  try {
    const msg = new TextDecoder().decode(fromBase64(parts[0]));
    const value = JSON.parse(msg);
    if (value.role !== "owner" || !Number.isFinite(value.exp) || value.exp < Date.now() || value.exp > Date.now() + SESSION_MS) return false;
    const expected = toBase64(await hmac(env.SESSION_SECRET, parts[0]));
    return equal(expected, parts[1]);
  } catch { return false; }
}
async function makeSession(env) {
  const body = toBase64(encoder.encode(JSON.stringify({role:"owner", exp:Date.now() + SESSION_MS, nonce:crypto.randomUUID()})));
  return body + "." + toBase64(await hmac(env.SESSION_SECRET, body));
}
// A machine-only reader for the same aggregate response as the owner dashboard.
const DOT_READER_SPKI = "MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEH9b6H+pM99p9CRtlAGNt5wpx/AR3hgMQc2QAAYa4gDD3kwU0unr7+koJpOp3/IIuGttr14Pet66z2GhBAkClQw==";
const DOT_READER_ROUTE = "/api/dot-reader/v1/stats";
const DOT_READER_AUDIENCE = "actinguk-analytics:dot-reader:v1";
async function verifyDotReader(request,env) {
  if(env.DOT_READER_ENABLED!=="1" || env.DOT_READER_DISABLED==="1" || request.method!=="GET")return false;
  const url=new URL(request.url);
  if(url.pathname!==DOT_READER_ROUTE || url.search.length>200)return false;
  const timestamp=request.headers.get("X-AU-Reader-Time")||"";
  const signature=request.headers.get("X-AU-Reader-Signature")||"";
  if(!/^\d{10}$/.test(timestamp)||!/^[A-Za-z0-9_-]{86}$/.test(signature)||
     Math.abs(Math.floor(Date.now()/1000)-Number(timestamp))>45)return false;
  try {
    const key=await crypto.subtle.importKey("spki",fromBase64(env.DOT_READER_PUBLIC_KEY||DOT_READER_SPKI),
      {name:"ECDSA",namedCurve:"P-256"},false,["verify"]);
    const message=[DOT_READER_AUDIENCE,request.method,url.pathname+url.search,timestamp].join("\n");
    return await crypto.subtle.verify({name:"ECDSA",hash:"SHA-256"},key,fromBase64(signature),encoder.encode(message));
  } catch {return false;}
}
function device(agent) {
  if (/iPad|Tablet|Silk|Kindle/i.test(agent)) return "Tablet";
  if (/Mobile|Android|iPhone|iPod/i.test(agent)) return "Mobile";
  return "Desktop";
}
function browserFamily(ua) {
  if (/Instagram/i.test(ua)) return "Instagram in-app";
  if (/FBAN|FBAV|FB_IAB/i.test(ua)) return "Facebook in-app";
  if (/TikTok|BytedanceWebview/i.test(ua)) return "TikTok in-app";
  if (/Edg(?:e|A|iOS)?\//i.test(ua)) return "Edge";
  if (/OPR\/|Opera/i.test(ua)) return "Opera";
  if (/SamsungBrowser\//i.test(ua)) return "Samsung Internet";
  if (/Firefox\/|FxiOS\//i.test(ua)) return "Firefox";
  if (/Chrome\/|CriOS\//i.test(ua)) return "Chrome";
  if (/Safari\//i.test(ua)) return "Safari";
  return "Other / unknown";
}
function operatingSystem(ua) {
  if (/iPhone|iPad|iPod/i.test(ua)) return "iOS / iPadOS";
  if (/Android/i.test(ua)) return "Android";
  if (/Windows/i.test(ua)) return "Windows";
  if (/CrOS/i.test(ua)) return "ChromeOS";
  if (/Macintosh|Mac OS X/i.test(ua)) return "macOS";
  if (/Linux/i.test(ua)) return "Linux";
  return "Other / unknown";
}
function engine(host) {
  if (/^(?:[a-z0-9-]+\.)*google\.(?:com|[a-z]{2}|co\.[a-z]{2}|com\.[a-z]{2})$/i.test(host)) return "Google";
  for (const [domain,name] of Object.entries({"bing.com":"Bing","yahoo.com":"Yahoo","duckduckgo.com":"DuckDuckGo","ecosia.org":"Ecosia","search.brave.com":"Brave Search","yandex.com":"Yandex","yandex.ru":"Yandex","baidu.com":"Baidu","startpage.com":"Startpage"})) {
    if (host===domain || host.endsWith("."+domain)) return name;
  }
  return "";
}
function channel(host) {
  if (engine(host)) return "Organic search (referrer)";
  if (host==="Internal") return "Internal navigation";
  if (host==="Direct / unknown") return host;
  if (/(^|\.)(facebook\.com|instagram\.com|linkedin\.com|reddit\.com|tiktok\.com|x\.com|twitter\.com|t\.co|threads\.com|bsky\.app|youtube\.com)$/i.test(host)) return "Social";
  return "Other websites";
}
function referer(value) {
  try {
    const u = new URL(value);
    if (!["http:","https:"].includes(u.protocol)) return "Direct / unknown";
    if (["actinguk.com","www.actinguk.com","actinguk.github.io"].includes(u.hostname)) return "Internal";
    return u.hostname.slice(0, 80);
  } catch { return "Direct / unknown"; }
}
function headshotDetail(request, ua, ref, detail) {
  const raw = request.cf?.region;
  const region = typeof raw === "string" && /^[\p{L}\p{M}0-9 .,'’()\-]{1,80}$/u.test(raw) ? raw : "Unknown";
  const destination = ["/", "/faq", "/headshot-prices"].includes(detail) ? detail : "Unknown / other";
  return JSON.stringify({region, browser:browserFamily(ua), os:operatingSystem(ua), channel:channel(ref), destination});
}
async function collect(request, env) {
  const origin = request.headers.get("Origin") || "";
  if (!ALLOWED.has(origin)) return respond("", 403, "text/plain");
  if (request.headers.get("Sec-GPC")==="1" || request.headers.get("DNT")==="1")
    return respond("",204,"text/plain",{"Access-Control-Allow-Origin":origin,"Vary":"Origin"});
  const body=await readText(request,2048,["text/plain","application/json"]);
  let payload;
  try { payload=JSON.parse(body); } catch { return respond("",400,"text/plain"); }
  if(!payload || Array.isArray(payload) || typeof payload!=="object") return respond("",400,"text/plain");
  const type = payload.type;
  const path = payload.path;
  if (!["pageview","audio_play","headshot_click","site_search",...HEADSHOT_EVENTS,...HOME_EVENTS,"section_navigation"].includes(type)) return respond("", 400, "text/plain");
  if (typeof path !== "string" || !path.startsWith("/") || path.startsWith("//") || path.length > 240 || /[\r\n<>]/.test(path)) return respond("", 400, "text/plain");
  if (type==="headshot_click" && /[?#]/.test(path)) return respond("",400,"text/plain");
  if (HEADSHOT_EVENTS.includes(type) && !HEADSHOT_GUIDE_PATH.test(path)) return respond("",400,"text/plain");
  if (HOME_EVENTS.includes(type) && !HOME_ROUTE.test(path)) return respond("",400,"text/plain");
  if (type==="section_navigation" && !SECTION_TARGETS.has(payload.detail)) return respond("",400,"text/plain");
  if (path.startsWith("/statistics/")) return respond("", 204, "text/plain", {"Access-Control-Allow-Origin":origin,"Vary":"Origin"});
  const now = new Date();
  if(!await allowAttempt(env,await ipKey(request,env,"collect:"+now.toISOString().slice(0,10)),now.getTime(),60000,120))
    return respond("",429,"text/plain",{"Retry-After":"60","Access-Control-Allow-Origin":origin,"Vary":"Origin"});
  const at = now.toISOString();
  const day = at.slice(0,10);
  const key = await visitorKey(request, env, day);
  const country = /^[A-Z]{2}$/.test(request.cf?.country || "") ? request.cf.country : "ZZ";
  const ua = request.headers.get("User-Agent") || "";
  const ref = referer(payload.ref);
  // Never retain the text entered into the visitor-facing directory search box.
  const detail = type==="pageview" ? JSON.stringify({browser:browserFamily(ua),os:operatingSystem(ua),engine:engine(ref),channel:channel(ref)}) : type==="headshot_click" ? headshotDetail(request,ua,ref,payload.detail) : type==="section_navigation"?payload.detail:"";
  await env.DB.prepare(
    "INSERT INTO au_events (day, kind, path, referrer, country, device, daily_visitor, detail, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
  ).bind(day, type, path, ref, country, device(ua), key, detail, at).run();
  return respond("", 204, "text/plain", {"Access-Control-Allow-Origin":origin,"Vary":"Origin"});
}
async function login(request, env) {
  if (request.headers.get("Origin") !== new URL(request.url).origin) return respond("Forbidden",403,"text/plain");
  const form=new URLSearchParams(await readText(request,2048,["application/x-www-form-urlencoded"]));
  const values=form.getAll("password");
  if(values.length!==1 || !values[0] || values[0].length>512) return respond("Invalid request",400,"text/plain");
  const token=await ipKey(request,env,"admin-login");
  if(!await allowAttempt(env,token,Date.now(),900000,7))
    return respond("Too many attempts. Try again later.",429,"text/plain",{"Retry-After":"900"});
  if(!await verifyPassword(values[0],env)) return respond("Incorrect password",401,"text/plain");
  await env.DB.prepare("DELETE FROM au_login_attempts WHERE key=?").bind(token).run();
  const cookie = await makeSession(env);
  return respond("",303,"text/plain",{"Location":"/","Set-Cookie":"au_session="+cookie+"; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=43200"});
}
const P = "FROM selected WHERE kind='pageview'";
const jsonField = key => "COALESCE(NULLIF(json_extract(CASE WHEN json_valid(detail) THEN detail ELSE '{}' END, '$."+key+"'),''),'Other / unknown')";
const group = (metric, field, extra="") => "SELECT day,'"+metric+"' AS metric,"+field+" AS label,COUNT(*) AS total "+P+extra+" GROUP BY day,"+field;
// Cloudflare D1 enforces a smaller compound SELECT limit than desktop SQLite.
const EDITION = "CASE WHEN substr(path,1,7)='/zh-cn/' THEN 'zh-cn' WHEN substr(path,1,4) IN ('/de/','/fr/','/es/','/ko/','/ja/','/it/','/uk/') THEN substr(path,2,2) ELSE 'en' END";
const METRICS = {
  views:["summary","SELECT day,'summary' AS metric,'views' AS label,COUNT(*) AS total "+P+" GROUP BY day"," AND label='views'"],
  visitor_days:["summary","SELECT day,'summary' AS metric,'visitor_days' AS label,COUNT(DISTINCT daily_visitor) AS total "+P+" GROUP BY day"," AND label='visitor_days'"],
  pages:["pages",group("pages","path")], referrers:["referrers",group("referrers","referrer")],
  countries:["countries",group("countries","country")], devices:["devices",group("devices","device")],
  country_visitors:["country_visitors","SELECT day,'country_visitors' AS metric,country AS label,COUNT(DISTINCT daily_visitor) AS total "+P+" GROUP BY day,country"],
  browsers:["browsers",group("browsers",jsonField("browser"))], systems:["systems",group("systems",jsonField("os"))],
  channels:["channels",group("channels",jsonField("channel"))],
  engines:["engines",group("engines",jsonField("engine")," AND "+jsonField("engine")+"!='Other / unknown'")],
  editions:["editions",group("editions",EDITION)],
  landing_pages:["landing_pages",group("landing_pages","path"," AND referrer!='Internal'")],
  organic_landing_pages:["organic_landing_pages",group("organic_landing_pages","path"," AND "+jsonField("engine")+"!='Other / unknown'")],
  section_navigation:["section_navigation","SELECT day,'section_navigation' AS metric,detail AS label,COUNT(*) AS total FROM selected WHERE kind='section_navigation' GROUP BY day,detail"],
  home_portraits_by_edition:["home_portraits_by_edition","SELECT day,'home_portraits_by_edition' AS metric,("+EDITION+") || ':' || kind AS label,COUNT(*) AS total FROM selected WHERE kind IN ('home_portrait_click','home_portrait_impression') GROUP BY day,label"],
  actions:["actions","SELECT day,'actions' AS metric,kind AS label,COUNT(*) AS total FROM selected WHERE kind!='pageview' GROUP BY day,kind"]
};
// Hourly totals use the existing UTC event timestamps. No visitor key is archived.
const HOUR = "substr(at,12,2)";
const hourlyMetric = (metric,kind,count="COUNT(*)") => [
  metric,"SELECT day,'"+metric+"' AS metric,"+HOUR+" AS label,"+count+
    " AS total FROM selected WHERE kind='"+kind+"' GROUP BY day,"+HOUR
];
const HOURLY = {
  views:hourlyMetric("hourly_views","pageview"),
  visitors:hourlyMetric("hourly_visitors","pageview","COUNT(DISTINCT daily_visitor)"),
  headshots:hourlyMetric("hourly_headshots","headshot_click"),
  audio:hourlyMetric("hourly_audio","audio_play")
};
function validDate(date) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date || "") || date.startsWith("0000-")) return false;
  const stamp=Date.parse(date+"T00:00:00.000Z");
  return Number.isFinite(stamp)&&new Date(stamp).toISOString().slice(0,10)===date;
}
function reportRange(params,now=new Date()) {
  const today=now.toISOString().slice(0,10);
  const days=Number(params.get("days")||30);
  const all=params.get("period")==="all";
  const fallback=new Date(now.getTime()-([1,7,30,90,365].includes(days)?days-1:29)*DAY_MS).toISOString().slice(0,10);
  const start=all?"0001-01-01":(params.get("start")||fallback);
  const end=params.get("end")||today;
  return validDate(start)&&validDate(end)&&start<=end&&end<=today?{start,end,all}:null;
}
async function stats(env,range) {
  const {start,end,all}=range;
  // Today's rows and archived days are disjoint: the archive write and raw
  // deletion commit together. Reports never add the same visit twice.
  const period=Date.parse(end)-Date.parse(start);
  const granularity=all?"month":period>DAY_MS*2000?"year":period>DAY_MS*95?"month":"day";
  const bucket=granularity==="year"?"substr(day,1,4)":granularity==="month"?"substr(day,1,7)":"day";
  function report(spec,key="label",limit=" LIMIT 100") {
    const [metric,raw,labelFilter=""]=spec;
    const sql="WITH selected AS (SELECT * FROM au_events WHERE day BETWEEN ? AND ?), combined AS ("+raw+
      " UNION ALL SELECT day,metric,label,total FROM au_daily_stats WHERE metric=? AND day BETWEEN ? AND ?"+labelFilter+
      ") SELECT "+key+" AS label,SUM(total) AS value FROM combined GROUP BY "+key+
      (key==="label"?" ORDER BY value DESC,label"+limit:" ORDER BY "+key);
    return env.DB.prepare(sql).bind(start,end,metric,start,end);
  }
  const names=Object.keys(METRICS);
  const trendMetrics=[
    METRICS.views,METRICS.visitor_days,
    ["actions","SELECT day,'actions' AS metric,kind AS label,COUNT(*) AS total FROM selected WHERE kind='headshot_click' GROUP BY day,kind"," AND label='headshot_click'"],
    ["actions","SELECT day,'actions' AS metric,kind AS label,COUNT(*) AS total FROM selected WHERE kind='audio_play' GROUP BY day,kind"," AND label='audio_play'"]
  ];
  const reports=[...names.map(k=>report(METRICS[k],"label",k==="countries"||k==="country_visitors"?" LIMIT 260":" LIMIT 100")),
    ...trendMetrics.map(spec=>report(spec,bucket,"")),
    env.DB.prepare("SELECT query AS label,clicks,impressions,ctr,position FROM au_search_queries ORDER BY clicks DESC,impressions DESC LIMIT 100")];
  const oneDay=!all&&start===end;
  const hourlyNames=Object.keys(HOURLY);
  if(oneDay) {
    reports.push(...hourlyNames.map(k=>report(HOURLY[k],"label","")));
    reports.push(env.DB.prepare("SELECT EXISTS(SELECT 1 FROM au_events WHERE day=?) AS live").bind(start));
  }
  // Historical English opens are available from the existing page rollup.
  reports.push(env.DB.prepare("SELECT SUM(total) AS value FROM (SELECT COUNT(*) AS total FROM au_events WHERE kind='pageview' AND path=? AND day BETWEEN ? AND ? UNION ALL SELECT SUM(total) AS total FROM au_daily_stats WHERE metric='pages' AND label=? AND day BETWEEN ? AND ?)").bind(HEADSHOT_GUIDE,start,end,HEADSHOT_GUIDE,start,end));
  const rows=await env.DB.batch(reports);
  const by=Object.fromEntries(names.map((name,i)=>[name,rows[i].results]));
  const trends=Object.fromEntries(["views","visitors","headshots","audio"].map((key,i)=>[key,rows[names.length+i].results]));
  const hourlyOffset=names.length+trendMetrics.length+1;
  let hourly=null;
  if(oneDay){
    const series=Object.fromEntries(hourlyNames.map((key,i)=>[key,rows[hourlyOffset+i].results]));
    const now=new Date();
    const inProgress=start===now.toISOString().slice(0,10);
    const available=inProgress||hourlyNames.some(k=>series[k].length)||!!rows[hourlyOffset+hourlyNames.length].results[0]?.live;
    hourly={available,inProgress,throughHour:inProgress?now.getUTCHours():23,series};
  }
  const actionCount=key=>Number(by.actions.find(row=>row.label===key)?.value||0);
  const galleryViews=actionCount("headshot_gallery_view");
  const photoClicks=actionCount("headshot_gallery_click");
  const headshotFunnel={pageViews:Number(rows.at(-1).results[0]?.value||0),trackedViews:actionCount("headshot_guide_view"),galleryViews,photoClicks,priceClicks:actionCount("headshot_price_click"),portfolioClicks:actionCount("headshot_portfolio_click"),photoCTR:galleryViews>0&&photoClicks<=galleryViews?photoClicks/galleryViews:null};
  const homeImpressions=actionCount("home_portrait_impression"), homeClicks=actionCount("home_portrait_click");
  const discovery={homePortrait:{impressions:homeImpressions,clicks:homeClicks,ctr:homeImpressions>0&&homeClicks<=homeImpressions?homeClicks/homeImpressions:null,byEdition:by.home_portraits_by_edition},editions:by.editions,landingPages:by.landing_pages,organicLandingPages:by.organic_landing_pages,sectionNavigation:by.section_navigation};
  return {start,end,since:start,all,granularity,hourly,headshotFunnel,discovery,overview:{views:Number(by.views[0]?.value||0),visitor_days:Number(by.visitor_days[0]?.value||0)},daily:trends.views,trends,pages:by.pages,referrers:by.referrers,countries:by.countries,country_visitors:by.country_visitors,devices:by.devices,browsers:by.browsers,systems:by.systems,engines:by.engines,channels:by.channels,actions:by.actions,terms:rows[names.length+trendMetrics.length].results,days:Math.floor(period/DAY_MS)+1};
}

const REFERRALS = "FROM selected WHERE kind='headshot_click'";
/** @returns {[string,string]} */
const referralGroup = (metric,field) => [metric,"SELECT day,'"+metric+"' AS metric,"+field+" AS label,COUNT(*) AS total "+REFERRALS+" GROUP BY day,label"];
const REFERRAL_DIMENSIONS = {
  countries:referralGroup("headshot_countries","country"),
  regions:referralGroup("headshot_regions","country || ' / ' || "+jsonField("region")),
  devices:referralGroup("headshot_devices","device"),
  browsers:referralGroup("headshot_browsers",jsonField("browser")),
  systems:referralGroup("headshot_systems",jsonField("os")),
  channels:referralGroup("headshot_channels",jsonField("channel")),
  referrers:referralGroup("headshot_referrers","referrer"),
  pages:referralGroup("headshot_pages","path"),
  editions:referralGroup("headshot_editions",EDITION),
  destinations:referralGroup("headshot_destinations",jsonField("destination"))
};
const REFERRAL_EVENT = "json_object('at',at,'page',path,'country',country,'region',"+jsonField("region")+
  ",'device',device,'browser',"+jsonField("browser")+",'os',"+jsonField("os")+
  ",'referrer',referrer,'channel',"+jsonField("channel")+",'edition',"+EDITION+",'destination',"+jsonField("destination")+")";
const RECENT_REFERRALS=referralGroup("headshot_recent",REFERRAL_EVENT);
function referralCutoff(now=new Date()) {
  return new Date(now.getTime()-(REFERRAL_LOG_DAYS-1)*DAY_MS).toISOString().slice(0,10);
}
async function headshotReport(env,range) {
  const {start,end}=range;
  const report = ([metric,raw],from=start,limit=100) => env.DB.prepare(
    "WITH selected AS (SELECT * FROM au_events WHERE day BETWEEN ? AND ?), combined AS ("+raw+
    " UNION ALL SELECT day,metric,label,total FROM au_daily_stats WHERE metric=? AND day BETWEEN ? AND ?) "+
    "SELECT label,SUM(total) AS value FROM combined GROUP BY label ORDER BY "+
    (metric==="headshot_recent" ? "json_extract(label,'$.at') DESC,label" : "value DESC,label") + " LIMIT "+limit
  ).bind(from,end,metric,from,end);
  const startRecent=referralCutoff()>start?referralCutoff():start;
  const names=Object.keys(REFERRAL_DIMENSIONS);
  const requests=names.map(n=>report(REFERRAL_DIMENSIONS[n],start,n==="countries"?260:100));
  requests.push(report(RECENT_REFERRALS,startRecent,REFERRAL_LOG_LIMIT+1));
  const results=await env.DB.batch(requests);
  const breakdown=Object.fromEntries(names.map((n,i)=>[n,results[i].results]));
  const recent=results.at(-1).results;
  return {breakdown, recent:recent.slice(0,REFERRAL_LOG_LIMIT).map(x=>({...JSON.parse(x.label),count:x.value})),
    recentStart:startRecent, recentLimit:REFERRAL_LOG_LIMIT, truncated:recent.length>REFERRAL_LOG_LIMIT};
}

async function archive(env) {
  // 03:11 UTC: archive completed days. Commit counters and erase raw rows
  // atomically per day. Never delete a day's rows if its summary failed.
  const pending=await env.DB.prepare("SELECT DISTINCT day FROM au_events WHERE day<date('now') ORDER BY day LIMIT 3").all();
  for (const {day} of pending.results) {
    const counters=[...Object.values(METRICS),...Object.values(HOURLY),...Object.values(REFERRAL_DIMENSIONS),...(day>=referralCutoff()?[RECENT_REFERRALS]:[])].map(([,raw])=>env.DB.prepare(
      "INSERT OR REPLACE INTO au_daily_stats(day,metric,label,total) WITH selected AS (SELECT * FROM au_events WHERE day=?) "+raw
    ).bind(day));
    await env.DB.batch([...counters,env.DB.prepare("DELETE FROM au_events WHERE day=?").bind(day)]);
  }
  await env.DB.prepare("DELETE FROM au_daily_stats WHERE metric='headshot_recent' AND day<?").bind(referralCutoff()).run();
  await env.DB.prepare("DELETE FROM au_login_attempts WHERE window_start < ?").bind(Date.now()-2*DAY_MS).run();
}
function parseCSV(text) {
  const rows = [];
  let field="", row=[], quote=false;
  text = text.replace(/^\uFEFF/,"");
  for (let i=0;i<text.length;i++) {
    const ch=text[i];
    if (ch === '"') { if (quote && text[i+1]==='"') {field+='"';i++;} else quote=!quote; }
    else if (ch === "," && !quote) {row.push(field);field="";}
    else if ((ch==="\n" || ch==="\r") && !quote) {if(ch==="\r"&&text[i+1]==="\n")i++;row.push(field); if(row.some(x=>x.trim())) rows.push(row);row=[];field="";}
    else field+=ch;
  }
  if (quote) throw new Error("Unclosed quote in CSV");
  row.push(field);if(row.some(x=>x.trim()))rows.push(row);
  return rows;
}
async function importCSV(request, env) {
  if (request.headers.get("Origin") !== new URL(request.url).origin) return json({error:"Invalid origin"},403);
  const csv=await readText(request,MAX_CSV,["text/csv","text/plain"]);
  try {
    const rows=parseCSV(csv);
    const heads=(rows.shift()||[]).map(x=>x.trim().toLowerCase());
    const q=heads.findIndex(x=>["top queries","query","queries"].includes(x));
    const c=heads.indexOf("clicks"),i=heads.indexOf("impressions"),t=heads.indexOf("ctr"),p=heads.indexOf("position");
    if([q,c,i].some(n=>n<0)) return json({error:"Expected Search Console Queries CSV with Top queries, Clicks and Impressions columns"},400);
    const stmts=[env.DB.prepare("DELETE FROM au_search_queries")];
    let total=0;
    for(const row of rows.slice(0,500)) {
      const query=(row[q]||"").trim().slice(0,180);
      const clicks=Number(row[c]),impressions=Number(row[i]);
      const ctr=t<0?0:parseFloat(String(row[t]||"0").replace("%",""))/100;
      const position=p<0?0:Number(row[p]);
      if(!query || !Number.isFinite(clicks) || !Number.isFinite(impressions) || clicks<0 || impressions<0)continue;
      stmts.push(env.DB.prepare("INSERT OR REPLACE INTO au_search_queries (query,clicks,impressions,ctr,position,updated_at) VALUES (?,?,?,?,?,datetime('now'))")
        .bind(query,Math.round(clicks),Math.round(impressions),Number.isFinite(ctr)?ctr:0,Number.isFinite(position)?position:0));
      total++;
    }
    if(!total)return json({error:"No valid search query rows"},400);
    await env.DB.batch(stmts);
    return json({imported:total});
  } catch(e) {
    if(e.message==="Unclosed quote in CSV") return json({error:"Unclosed quote in CSV"},400);
    throw e;
  }
}
export default {
  async fetch(request,env) {
    const pathname=new URL(request.url).pathname;
    if(pathname==="/health" && request.method==="GET") {
      let ready=usable(env);
      if(ready) {try{await env.DB.prepare("SELECT 1 FROM au_events LIMIT 1").first();await env.DB.prepare("SELECT 1 FROM au_daily_stats LIMIT 1").first();}catch{ready=false;}}
      return respond(JSON.stringify({ready}),200,"application/json; charset=utf-8",{"X-ActingUK-Analytics-Revision":"headshot-referrals-v1"});
    }
    if(!usable(env)) return respond("Analytics not configured",503,"text/plain");
    try {
      if(pathname==="/collect" && request.method==="POST")return await collect(request,env);
      if(pathname==="/login" && request.method==="POST")return await login(request,env);
      if(pathname==="/logout" && request.method==="POST") {
        if (request.headers.get("Origin") !== new URL(request.url).origin) return respond("Forbidden",403,"text/plain");
        return respond("",303,"text/plain",{"Location":"/","Set-Cookie":"au_session=; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=0"});
      }
      if(pathname==="/app.css" && request.method==="GET")return respond(STYLES,200,"text/css; charset=utf-8");
      if(pathname===DOT_READER_ROUTE) {
        if(!await verifyDotReader(request,env))return respond("Unauthorised",401,"text/plain");
        const range=reportRange(new URL(request.url).searchParams);
        if(!range)return json({error:"Invalid UTC date range"},400);
        return json(await stats(env,range));
      }
      const authorised=await session(request,env);
      // Native same-origin sign-in and sign-out forms need a non-null Origin.
      // Keep cross-origin referrers suppressed and keep both POST origin checks strict.
      if(pathname==="/" && request.method==="GET")return respond(authorised?DASHBOARD:LOGIN,200,"text/html; charset=utf-8",{"Referrer-Policy":"same-origin"});
      if(!authorised)return respond("Unauthorised",401,"text/plain");
      if(pathname==="/app.js" && request.method==="GET")return respond(CLIENT,200,"text/javascript; charset=utf-8");
      if(pathname==="/api/stats" && request.method==="GET") {
        const range=reportRange(new URL(request.url).searchParams);
        if(!range)return json({error:"Choose valid dates: start before or on end, and end no later than today (UTC)."},400);
        return json({...await stats(env,range),headshotReferrals:await headshotReport(env,range)});
      }
      if(pathname==="/api/import" && request.method==="POST")return await importCSV(request,env);
      return respond("Not found",404,"text/plain");
    }catch(e){
      if(e instanceof RequestError) return pathname==="/api/import"
        ? json({error:e.message},e.status) : respond(e.message,e.status,"text/plain");
      console.error("Analytics request failed");
      return respond("Service unavailable",503,"text/plain");
    }
  },
  async scheduled(_event,env,ctx) {
    ctx.waitUntil(archive(env));
  }
};
