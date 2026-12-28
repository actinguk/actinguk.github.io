import assert from "node:assert/strict";
import test from "node:test";
import worker from "./worker.js";

const sqlCalls=[];
const DB={
  prepare(sql){
    return {
      bind(...params){this.params=params;return this;},
      async run(){sqlCalls.push({sql,params:this.params||[]});return {success:true};},
      async first(){return sql.includes("RETURNING failures")?{failures:1}:null;},
      async all(){return {results:[]};}
    };
  },
  async batch(statements){return Promise.all(statements.map(s=>s.all()));}
};
const env={DB,ADMIN_PASSWORD:"a-very-long-test-password",HASH_SECRET:"test-hash-secret-123456789abcdef",SESSION_SECRET:"test-session-secret-123456789abcdef"};
const url="https://actinguk-analytics.example.workers.dev";
function request(path,options={}){return new Request(url+path,options);}

test("readiness requires all secrets and an accessible database",async()=>{
  const ok=await worker.fetch(request("/health"),env);
  assert.equal(ok.status,200);
  assert.deepEqual(await ok.json(),{ready:true});
  const missing=await worker.fetch(request("/health"),{...env,DB:null});
  assert.deepEqual(await missing.json(),{ready:false});
});
test("dashboard and statistics never reveal private data before login",async()=>{
  const root=await worker.fetch(request("/"),env);
  assert.equal(root.status,200);
  assert.match(await root.text(),/Unlock dashboard/);
  assert.equal(root.headers.get("Referrer-Policy"),"same-origin");
  assert.equal((await worker.fetch(request("/app.js"),env)).status,401);
  assert.equal((await worker.fetch(request("/api/stats"),env)).status,401);
  assert.match(root.headers.get("content-security-policy"),/frame-ancestors 'none'/);
});
test("beacon enforces expected origin, path and body and stores no raw IP",async()=>{
  const body=JSON.stringify({type:"pageview",path:"/news/test.html",ref:"https://www.google.com/"});
  const wrong=await worker.fetch(request("/collect",{method:"POST",headers:{Origin:"https://evil.example","Content-Type":"text/plain"},body}),env);
  assert.equal(wrong.status,403);
  const invalid=await worker.fetch(request("/collect",{method:"POST",headers:{Origin:"https://actinguk.com","Content-Type":"text/plain"},body:JSON.stringify({type:"pageview",path:"//evil"})}),env);
  assert.equal(invalid.status,400);
  const okay=await worker.fetch(request("/collect",{method:"POST",headers:{Origin:"https://actinguk.com","Content-Type":"text/plain","User-Agent":"Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X)","CF-Connecting-IP":"198.51.100.4"},body}),env);
  assert.equal(okay.status,204);
  assert.equal(await okay.text(),"");
  const stored=sqlCalls.at(-1);
  assert.match(stored.sql,/INSERT INTO au_events/);
  assert.equal(stored.params[2],"/news/test.html");
  assert.equal(stored.params[3],"www.google.com");
  assert.equal(stored.params[5],"Mobile");
  assert.ok(!JSON.stringify(stored).includes("198.51.100.4"));
});
test("funnel accepts only exact guide paths without storing click details",async()=>{
  const send=(type,path)=>worker.fetch(request("/collect",{method:"POST",headers:{Origin:"https://actinguk.com","Content-Type":"text/plain"},body:JSON.stringify({type,path,detail:"must not store"})}),env);
  for(const type of ["headshot_guide_view","headshot_gallery_view","headshot_gallery_click","headshot_price_click","headshot_portfolio_click"]){
    const before=sqlCalls.length;
    assert.equal((await send(type,"/journal/acting-headshots-london.html/extra")).status,400);
    assert.equal((await send(type,"/news/test.html")).status,400);
    assert.equal(sqlCalls.length,before);
    assert.equal((await send(type,"/uk/journal/acting-headshots-london.html")).status,204);
    assert.equal(sqlCalls.at(-1).params[1],type);
    assert.equal(sqlCalls.at(-1).params[7],"");
  }
});
test("login grants an expiring signed session and logout clears it",async()=>{
  const form=new URLSearchParams({password:env.ADMIN_PASSWORD});
  const reply=await worker.fetch(request("/login",{method:"POST",headers:{Origin:url,"Content-Type":"application/x-www-form-urlencoded"},body:form}),env);
  assert.equal(reply.status,303);
  const cookie=reply.headers.get("Set-Cookie");
  assert.match(cookie,/HttpOnly; Secure; SameSite=Strict/);
  const token=cookie.split(";")[0];
  const stats=await worker.fetch(request("/api/stats?days=7",{headers:{Cookie:token}}),env);
  assert.equal(stats.status,200);
  const data=await stats.json();
  assert.equal(data.days,7);
  const dashboard=await worker.fetch(request("/",{headers:{Cookie:token}}),env);
  assert.equal(dashboard.headers.get("Referrer-Policy"),"same-origin");
  const logout=await worker.fetch(request("/logout",{method:"POST",headers:{Origin:url,Cookie:token}}),env);
  assert.equal(logout.status,303);
  assert.match(logout.headers.get("set-cookie"),/Max-Age=0/);
});

test("archives older days without losing views or doubling the live total",async()=>{
  const {DatabaseSync}=await import("node:sqlite");
  const {readFileSync}=await import("node:fs");
  const sql=new DatabaseSync(":memory:");
  sql.exec(readFileSync(new URL("./schema.sql",import.meta.url),"utf8"));
  const d1={
    prepare(query){
      assert.ok((query.match(/UNION ALL/g)||[]).length<=1,"one compound term pair at most on D1");
      const stmt=sql.prepare(query);
      return{ bind(...args){this.args=args;return this;}, async first(){return stmt.get(...(this.args||[]));}, async all(){return {results:stmt.all(...(this.args||[]))};}, async run(){return stmt.run(...(this.args||[]));} };
    },
    async batch(jobs){sql.exec("BEGIN");try{const results=[];for(const job of jobs)results.push(await job.all());sql.exec("COMMIT");return results;}catch(e){sql.exec("ROLLBACK");throw e;}}
  };
  const live={...env,DB:d1};
  const insert=sql.prepare("INSERT INTO au_events(day,kind,path,referrer,country,device,daily_visitor,detail,at) VALUES (?, 'pageview','/news/test.html','www.bing.com','GB','Desktop',?,?,?)");
  const details=JSON.stringify({browser:"Edge",os:"Windows",engine:"Bing",channel:"Organic search (referrer)"});
  insert.run("2015-02-03","old-hash",details,"2015-02-03 08:10:00");
  insert.run("2015-02-03","old-hash",details,"2015-02-03T08:15:00Z");
  insert.run("2015-02-03","old-hash",details,"2015-02-03T19:35:00Z");
  sql.exec("INSERT INTO au_daily_stats VALUES ('2015-02-02','summary','views',9)");
  const track=sql.prepare("INSERT INTO au_events (day,kind,path,referrer,country,device,daily_visitor,detail) VALUES ('2015-02-03',?,'/news/test.html','Internal','GB','Desktop','old-hash','')");
  track.run("audio_play");track.run("audio_play");track.run("headshot_click");
  const guide="/journal/acting-headshots-london.html";
  const funnelTrack=sql.prepare("INSERT INTO au_events (day,kind,path,referrer,country,device,daily_visitor,detail,at) VALUES ('2015-02-03',?,?,'Internal','GB','Desktop','old-hash','','2015-02-03T08:10:00Z')");
  sql.prepare("INSERT INTO au_daily_stats VALUES ('2015-02-02','pages',?,6)").run(guide);
  for (const kind of ["pageview","headshot_guide_view","headshot_guide_view","headshot_gallery_view","headshot_gallery_view","headshot_gallery_click","headshot_price_click","headshot_portfolio_click"]) funnelTrack.run(kind,guide);
  const form=new URLSearchParams({password:env.ADMIN_PASSWORD});
  const login=await worker.fetch(request("/login",{method:"POST",headers:{Origin:url},body:form}),live);
  const cookie=login.headers.get("Set-Cookie").split(";")[0];
  const call=async q=>worker.fetch(request("/api/stats?"+q,{headers:{Cookie:cookie}}),live);
  const before=await (await call("start=2010-01-01&end=2025-12-31")).json();
  assert.equal(before.overview.views,13);
  assert.deepEqual(before.headshotFunnel,{pageViews:7,trackedViews:2,galleryViews:2,photoClicks:1,priceClicks:1,portfolioClicks:1,photoCTR:0.5});
  assert.equal(before.overview.visitor_days,1);
  assert.deepEqual(before.engines,[{label:"Bing",value:3}]);
  assert.deepEqual(before.trends.visitors,[{label:"2015",value:1}]);
  assert.deepEqual(before.trends.headshots,[{label:"2015",value:1}]);
  assert.deepEqual(before.trends.audio,[{label:"2015",value:2}]);
  assert.deepEqual(before.country_visitors,[{label:"GB",value:1}]);
  const singleDay="start=2015-02-03&end=2015-02-03";
  const hours=(await (await call(singleDay)).json()).hourly;
  assert.equal(hours.available,true);
  assert.deepEqual(hours.series.views,[{label:"08",value:3},{label:"19",value:1}]);
  assert.deepEqual(hours.series.visitors,[{label:"08",value:1},{label:"19",value:1}]);
  let arch;
  await worker.scheduled({},live,{waitUntil(p){arch=p;}});
  await arch;
  assert.equal(sql.prepare("SELECT COUNT(*) AS n FROM au_events").get().n,0);
  assert.equal(sql.prepare("SELECT SUM(total) AS n FROM au_daily_stats WHERE metric='summary' AND label='views'").get().n,13);
  assert.ok(!JSON.stringify(sql.prepare("SELECT * FROM au_daily_stats").all()).includes("old-hash"));
  const after=await (await call("start=2010-01-01&end=2025-12-31")).json();
  assert.deepEqual(after,before);
  const all=await (await call("period=all")).json();
  assert.equal(all.overview.views,13);
  assert.deepEqual(all.headshotFunnel,before.headshotFunnel);
  const hourlyAfter=await (await call(singleDay)).json();
  assert.deepEqual(hourlyAfter.hourly,hours);
  assert.equal(hourlyAfter.overview.visitor_days,1);
  const old=await (await call("start=2015-02-02&end=2015-02-02")).json();
  assert.equal(old.overview.views,9);
  assert.equal(old.headshotFunnel.pageViews,6);
  assert.equal(old.headshotFunnel.photoCTR,null);
  assert.equal(old.hourly.available,false);
  const today=await (await call("days=1")).json();
  assert.equal(today.days,1);
  assert.equal(today.start,today.end);
  assert.equal(today.hourly.inProgress,true);
  assert.equal((await call("start=2025-02-29&end=2025-12-31")).status,400);
  assert.equal((await call("start=2020-01-01&end=2019-01-01")).status,400);
});

test("collects coarse browser, OS and engine without retaining directory search text",async()=>{
  const send=(type,detail)=>worker.fetch(request("/collect",{method:"POST",headers:{Origin:"https://actinguk.com","User-Agent":"Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 Chrome/128.0 Safari/537.36 Edg/128.0"},body:JSON.stringify({type,path:"/directory.html",ref:"https://www.bing.com/search?q=private",detail})}),env);
  await send("pageview","");
  assert.deepEqual(JSON.parse(sqlCalls.at(-1).params[7]),{browser:"Edge",os:"Windows",engine:"Bing",channel:"Organic search (referrer)"});
  await send("site_search","Name should never be kept");
  assert.equal(sqlCalls.at(-1).params[7],"");
});

test("private endpoints deny an anonymous request, even from the allowed collector origin",async()=>{
  for(const [path,method] of [["/api/stats","GET"],["/api/import","POST"],["/app.js","GET"]]){
    const res=await worker.fetch(request(path,{method,headers:{Origin:"https://actinguk.com"}}),env);
    assert.equal(res.status,401);
    assert.equal(res.headers.get("Access-Control-Allow-Origin"),null);
    assert.equal(res.headers.get("Cache-Control"),"no-store");
  }
  const wrongOrigin=await worker.fetch(request("/login",{method:"POST",headers:{Origin:"https://example.net"},body:new URLSearchParams({password:env.ADMIN_PASSWORD})}),env);
  assert.equal(wrongOrigin.status,403);
});

test("collector rejects excessive streamed bytes and malformed input before touching the DB",async()=>{
  const headers={Origin:"https://actinguk.com","Content-Type":"text/plain"};
  const stream=new ReadableStream({start(controller){controller.enqueue(new Uint8Array(1024));controller.enqueue(new Uint8Array(1024));controller.enqueue(new Uint8Array(1));controller.close();}});
  let called=false;
  const locked={...env,DB:{prepare(){called=true;throw Error("unexpected storage call");}}};
  for(const [body,status] of [[stream,413],["null",400],["[]",400],["{",400]]){
    const res=await worker.fetch(request("/collect",{method:"POST",headers,body,duplex:"half"}),locked);
    assert.equal(res.status,status);
  }
  assert.equal(called,false);
});

test("login budgets follow connections, and a verifier cannot fall back to the old password",async()=>{
  const {DatabaseSync}=await import("node:sqlite");
  const {readFileSync}=await import("node:fs");
  const {createHmac,pbkdf2Sync,randomBytes}=await import("node:crypto");
  const sql=new DatabaseSync(":memory:");
  sql.exec(readFileSync(new URL("./schema.sql",import.meta.url),"utf8"));
  const DB={
    prepare(query){
      const stmt=sql.prepare(query);
      return {args:[],bind(...args){this.args=args;return this;},async first(){return stmt.get(...this.args);},async run(){return stmt.run(...this.args);}};
    }
  };
  const password="mock verifier login password",salt=randomBytes(16);
  const peppered=createHmac("sha256",env.SESSION_SECRET).update(password).digest();
  const digest=pbkdf2Sync(peppered,salt,100000,32,"sha256");
  const hardened={...env,DB,ADMIN_PASSWORD_VERIFIER:["pbkdf2-v1",salt.toString("base64url"),digest.toString("base64url")].join("$")};
  const attempt=(secret,agent,ip="198.51.100.20")=>worker.fetch(request("/login",{method:"POST",headers:{Origin:url,"CF-Connecting-IP":ip,"User-Agent":agent},body:new URLSearchParams({password:secret})}),hardened);
  assert.equal((await attempt(env.ADMIN_PASSWORD,"a")).status,401);
  for(let i=0;i<6;i++) assert.equal((await attempt("wrong",String(i))).status,401);
  assert.equal((await attempt(password,"new agent")).status,429);
  const success=await attempt(password,"other client","198.51.100.21");
  assert.equal(success.status,303);
  assert.match(success.headers.get("Set-Cookie"),/HttpOnly; Secure; SameSite=Strict/);
});

test("homepage portrait and navigation events enforce route and fixed labels",async()=>{
 const send=(type,path,detail)=>worker.fetch(request("/collect",{method:"POST",headers:{Origin:"https://actinguk.com"},body:JSON.stringify({type,path,ref:"https://actinguk.com/ignored",detail})}),env);
 for (const h of ["/","/de/","/zh-cn/index.html"]) {
  assert.equal((await send("home_portrait_impression",h,"do not keep")).status,204);
  assert.equal(sqlCalls.at(-1).params[7],"");
  assert.equal((await send("home_portrait_click",h,"")).status,204);
 }
 assert.equal((await send("home_portrait_click","/journal/acting-headshots-london.html","")).status,400);
 assert.equal((await send("section_navigation","/de/","jobs")).status,204);
 assert.equal(sqlCalls.at(-1).params[7],"jobs");
 assert.equal((await send("section_navigation","/de/","search query text")).status,400);
});

test("dedicated signed reader rejects missing, wrong, stale and changed requests before database access",async()=>{
 const {generateKeyPairSync,sign}=await import("node:crypto");
 const pair=generateKeyPairSync("ec",{namedCurve:"P-256"});
 const path="/api/dot-reader/v1/stats?period=all";
 const context="actinguk-analytics:dot-reader:v1";
 const t=String(Math.floor(Date.now()/1000));
 const headersFor=(route,ts=t,method="GET")=>({
   "X-AU-Reader-Time":ts,
   "X-AU-Reader-Signature":sign("sha256",Buffer.from([context,method,route,ts].join("\n")),
     {key:pair.privateKey,dsaEncoding:"ieee-p1363"}).toString("base64url")
 });
 let batchCalls=0;
 const live={...env,DOT_READER_ENABLED:"1",DOT_READER_PUBLIC_KEY:pair.publicKey.export({type:"spki",format:"der"}).toString("base64"),
     DB:{prepare(sql){
       assert.match(sql,/^SELECT |^WITH selected /);
       assert.doesNotMatch(sql,/\b(?:INSERT INTO|UPDATE au_|DELETE FROM)\b/);
       return {bind(){return this;}};
     },async batch(q){batchCalls++;return q.map(()=>({results:[]}));}}};
 for(const [route,head,method] of [
   [path,{},"GET"],
   [path,headersFor(path,String(Number(t)-60)),"GET"],
   [path,headersFor(path),"POST"],
   [path+"&days=7",headersFor(path),"GET"],
   [path+"x",headersFor(path),"GET"]
 ]) assert.equal((await worker.fetch(request(route,{headers:head,method}),live)).status,401);
 assert.equal(batchCalls,0);
 const ok=await worker.fetch(request(path,{headers:headersFor(path)}),live);
 assert.equal(ok.status,200);
 const result=await ok.json();assert.equal(result.overview.views,0);assert.equal(result.headshotReferrals,undefined);
 assert.equal((await worker.fetch(request(path,{headers:headersFor(path)}),{...live,DOT_READER_ENABLED:undefined})).status,401);
 assert.equal(batchCalls,1);
 assert.equal((await worker.fetch(request(path,{headers:headersFor(path)}),{...live,DOT_READER_DISABLED:"1"})).status,401);
 assert.equal((await worker.fetch(request("/api/stats",{headers:headersFor("/api/stats")}),live)).status,401);
 assert.equal(batchCalls,1);
});

test("private headshot referrals preserve seven days of coarse detail and long-term counts without identifiers",async()=>{
  const {DatabaseSync}=await import("node:sqlite");
  const {readFileSync}=await import("node:fs");
  const sql=new DatabaseSync(":memory:");sql.exec(readFileSync(new URL("./schema.sql",import.meta.url),"utf8"));
  const d1={prepare(query){const stmt=sql.prepare(query);return{
    bind(...args){this.args=args;return this;},async first(){return stmt.get(...(this.args||[]));},async all(){return {results:stmt.all(...(this.args||[]))};},async run(){return stmt.run(...(this.args||[]));}};},
    async batch(jobs){sql.exec("BEGIN");try{const out=[];for(const j of jobs)out.push(await j.all());sql.exec("COMMIT");return out;}catch(e){sql.exec("ROLLBACK");throw e;}}};
  const live={...env,DB:d1};
  const headers={Origin:"https://actinguk.com","Content-Type":"text/plain","User-Agent":"Mozilla/5.0 (iPhone) Instagram 123","CF-Connecting-IP":"192.0.2.100"};
  const body=JSON.stringify({type:"headshot_click",path:"/fr/journal/acting-headshots-london.html",ref:"https://www.google.fr/search?q=private",detail:"/headshot-prices"});
  const req=request("/collect",{method:"POST",headers,body});
  Object.defineProperty(req,"cf",{value:{country:"GB",region:"England",city:"Private",latitude:"123",longitude:"456"}});
  assert.equal((await worker.fetch(req,live)).status,204);
  const row=sql.prepare("SELECT * FROM au_events").get();
  assert.equal(row.country,"GB");assert.equal(row.device,"Mobile");
  assert.deepEqual(JSON.parse(row.detail),{region:"England",browser:"Instagram in-app",os:"iOS / iPadOS",channel:"Organic search (referrer)",destination:"/headshot-prices"});
  assert.equal(row.referrer,"www.google.fr");
  assert.ok(!JSON.stringify(row).includes("192.0.2.100"));
  const day=new Date(Date.now()-86400000).toISOString().slice(0,10);
  sql.prepare("UPDATE au_events SET day=?,at=?").run(day,day+"T12:34:56.123Z");
  const login=await worker.fetch(request("/login",{method:"POST",headers:{Origin:url},body:new URLSearchParams({password:env.ADMIN_PASSWORD})}),live);
  const cookie=login.headers.get("Set-Cookie").split(";")[0];
  const report=async()=> (await (await worker.fetch(request("/api/stats?period=all",{headers:{Cookie:cookie}}),live)).json()).headshotReferrals;
  const before=await report();assert.equal(before.recent.length,1);
  assert.deepEqual(before.breakdown.countries,[{label:"GB",value:1}]);
  assert.equal(before.recent[0].at,day+"T12:34:56.123Z");
  assert.equal(before.recent[0].edition,"fr");
  assert.ok(!JSON.stringify(before).includes(row.daily_visitor));
  assert.ok(!JSON.stringify(before).includes("private"));
  let pending;await worker.scheduled({},live,{waitUntil(p){pending=p;}});await pending;
  assert.equal(sql.prepare("SELECT COUNT(*) AS n FROM au_events").get().n,0);
  assert.deepEqual(await report(),before);
  assert.ok(!JSON.stringify(sql.prepare("SELECT * FROM au_daily_stats").all()).includes(row.daily_visitor));
  sql.prepare("UPDATE au_daily_stats SET day='2020-01-01' WHERE metric='headshot_recent'").run();
  await worker.scheduled({},live,{waitUntil(p){pending=p;}});await pending;
  assert.equal(sql.prepare("SELECT COUNT(*) AS n FROM au_daily_stats WHERE metric='headshot_recent'").get().n,0);
  const final=await report();assert.equal(final.recent.length,0);assert.deepEqual(final.breakdown.countries,[{label:"GB",value:1}]);
  assert.equal((await worker.fetch(request("/collect",{method:"POST",headers:{...headers,"Sec-GPC":"1"},body}),live)).status,204);
  assert.equal(sql.prepare("SELECT COUNT(*) AS n FROM au_events").get().n,0);
});
