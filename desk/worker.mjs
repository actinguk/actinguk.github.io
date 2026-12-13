const origin = 'https://actinguk.com';
const choices = {approve:'Approve & publish',reject:'Disapprove',later:'Leave for later'};
const escape = s => String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const day = ms => new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/London'}).format(ms);
const sql = (e,q,...v) => e.DB.prepare(q).bind(...v);
const get = (e,id) => sql(e,'SELECT * FROM reviews WHERE id=?',id).first();
const check = (ok,status=400) => { if (!ok) throw status; };
const encode = s => new TextEncoder().encode(s);
const decode = s => Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0));
const json = s => JSON.parse(new TextDecoder().decode(decode(s)));
const hour = 3600000;
const categories = ['Production','London fringe','Casting announcement','Film and television','Festival','Industry news'];

export function parse(x) {
  const field = (k,max) => {
    check(typeof x[k]==='string' && x[k].trim() && x[k].length<=max && !/[\x00-\x1f\u202a-\u202e\u2066-\u2069]/i.test(x[k]));
    return x[k].trim();
  };
  const title=field('title',120), description=field('description',320), category=field('category',40);
  const name=field('name',100), email=field('email',254), source=field('source',500);
  check(categories.includes(category) && /^\S+@[^@\s]+\.[^@\s]+$/.test(email));
  let url;
  try { url=new URL(source); } catch { throw 400; }
  check(url.protocol==='https:' && !url.username && !url.password && !url.hash);
  check(typeof x.story==='string' && x.story.length<=10000);
  const paragraphs=x.story.split(/\n+/).map(s=>s.trim()).filter(Boolean);
  const words=paragraphs.join(' ').split(/\s+/).length;
  check(words>=150 && words<=400 && paragraphs.length>=2 && paragraphs.every(p=>p.length<=3500 && !/[\u202a-\u202e\u2066-\u2069]/.test(p)));
  const embargo=x.embargo?Date.parse(x.embargo):0;
  check(!x.embargo || (/^\d{4}-\d\d-\d\dT\d\d:\d\dZ$/.test(x.embargo) && Number.isFinite(embargo) && new Date(embargo).toISOString().slice(0,16)===x.embargo.slice(0,16) && embargo<Date.now()+60*24*hour));
  const section=category==='London fringe'?'london-fringe-theatre':'news';
  const article={section,title,description,category,source,paragraphs};
  if(section!=='news'){
    article.venue=field('venue',120);
    article.endDate=field('endDate',10);
    check(/^\d{4}-\d\d-\d\d$/.test(article.endDate) && Number.isFinite(Date.parse(article.endDate)) && new Date(article.endDate).toISOString().startsWith(article.endDate) && article.endDate>=day(Math.max(Date.now(),embargo)));
  }
  return {article,name,email,embargo};
}

export function message(e,row){
  const {article:a,name,email}=JSON.parse(row.data);
  const lines=[a.category+' · '+a.section,a.title,a.description,...a.paragraphs,
    ...(a.venue?[a.venue+' · ends '+a.endDate]:[]),'Source: '+a.source,
    'Embargo: '+(row.embargo?new Date(row.embargo).toUTCString():'None'),
    'Private contact: '+name+' <'+email+'>'];
  const review=e.BASE+'/review/'+row.id;
  const actions=Object.entries(choices).map(([decision,title])=>({
    type:'Action.Http',title,method:'POST',url:e.BASE+'/action',
    headers:[{name:'Content-Type',value:'application/json'}],
    body:JSON.stringify({id:row.id,decision})
  }));
  const card={type:'AdaptiveCard',version:'1.0',originator:e.PROVIDER_ID,hideOriginalBody:true,
    body:lines.map((text,i)=>({type:'TextBlock',wrap:true,text:text.replace(/([\\*_\[\]()`<>])/g,'\\$1'),weight:i===1?'Bolder':'Default'})),
    actions:[...actions,{type:'Action.OpenUrl',title:'Review online',url:review}]};
  const embed=e.PROVIDER_ID?'<script type="application/adaptivecard+json">'+JSON.stringify(card).replace(/</g,'\\u003c')+'</script>':'';
  const preview=lines.map((s,i)=>i===1?'<h2>'+escape(s)+'</h2>':'<p>'+escape(s)+'</p>').join('');
  const links=Object.entries(choices).map(([k,label])=>'<a style="display:inline-block;padding:12px;margin:4px;background:#e6eff0;color:#193548" href="'+review+'?choice='+k+'">'+escape(label)+'</a>').join(' ');
  return {card,preview,mail:{from:e.FROM,to:e.EDITOR_EMAIL,subject:'Acting UK | '+(row.state==='later'?'Reminder':'New submission')+' | '+a.title,
    html:'<!DOCTYPE html><html><head>'+embed+'</head><body>'+preview+links+'</body></html>'}};
}

// Validate signed tokens against fixed identity providers. Never trust a key URL from the request.
export async function verify(token,e,web=false){
  check(token && token.length<18000,401);
  const parts=token.split('.');
  check(parts.length===3,401);
  const [h,p,s]=parts, header=json(h), claims=json(p), now=Date.now()/1000;
  const issuer=web?e.ACCESS_ISSUER:'https://login.microsoftonline.com/'+e.TENANT_ID+'/v2.0';
  const aud=web?e.ACCESS_AUD:e.APP_ID;
  check(issuer && aud && claims.iss===issuer && header.alg==='RS256' && header.kid &&
    [].concat(claims.aud).includes(aud) && claims.exp>now && (!claims.nbf || claims.nbf<=now+30),401);
  if(web) check(claims.email?.toLowerCase()===e.EDITOR_EMAIL && e.EDITOR_EMAIL,403);
  else check(e.EDITOR_OID && claims.oid===e.EDITOR_OID && claims.tid===e.TENANT_ID &&
    claims.azp==='48af08dc-f6d2-435f-b2a7-069abd99c086' && claims.scp?.split(' ').includes('Review.Decide'),403);
  const keysUrl=web?issuer+'/cdn-cgi/access/certs':'https://login.microsoftonline.com/'+e.TENANT_ID+'/discovery/v2.0/keys';
  const keys=await (await fetch(keysUrl)).json();
  const jwk=keys.keys.find(k=>k.kid===header.kid && k.kty==='RSA');
  check(jwk,401);
  const key=await crypto.subtle.importKey('jwk',jwk,{name:'RSASSA-PKCS1-v1_5',hash:'SHA-256'},false,['verify']);
  check(await crypto.subtle.verify('RSASSA-PKCS1-v1_5',key,decode(s),encode(h+'.'+p)),401);
}

export async function decide(e,id,decision){
  check(Object.hasOwn(choices,decision));
  const now=Date.now();
  const result=await sql(e,"UPDATE reviews SET state=?,changed=?,reminder=? WHERE id=? AND state IN ('pending','later') AND created>?",
    decision==='approve'?'approved':decision==='reject'?'rejected':'later',now,decision==='later'?now+24*hour:null,id,now-90*24*hour).run();
  check(result.meta.changes,409);
  return decision==='approve'?'Approved. Publication will respect any embargo.':decision==='reject'?'Declined.':'Saved. Reminder in 24 hours.';
}

export async function processRow(e,row){
  const now=Date.now();
  if(row.state==='later' && row.reminder && row.reminder<=now){
    if((await sql(e,"UPDATE reviews SET reminder=? WHERE id=? AND reminder=? AND state='later'",now+hour,row.id,row.reminder).run()).meta.changes){
      await e.EMAIL.send(message(e,row).mail);
      await sql(e,"UPDATE reviews SET reminder=NULL WHERE id=? AND reminder=?",row.id,now+hour).run();
    }
    return;
  }
  if(row.state!=='approved'||row.embargo>now)return;
  if(!(await sql(e,"UPDATE reviews SET state='sending',changed=? WHERE id=? AND state='approved' AND embargo<=?",now,row.id,now).run()).meta.changes)return;
  const {article}=JSON.parse(row.data);
  const response=await fetch('https://api.github.com/repos/actinguk/actinguk.github.io/actions/workflows/approved-story.yml/dispatches',{
    method:'POST',headers:{Authorization:'Bearer '+e.DISPATCH_TOKEN,'User-Agent':'ActingUK-Desk','Content-Type':'application/json'},
    body:JSON.stringify({ref:'main',inputs:{id:row.id,article:JSON.stringify(article)}})
  });
  check(response.ok,502);
  await sql(e,"UPDATE reviews SET state='queued',changed=? WHERE id=? AND state='sending'",Date.now(),row.id).run();
}

const headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff',
  'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'",
  'Access-Control-Allow-Origin':origin,'Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'Content-Type'};
const response=(text,status=200,extra={})=>new Response(text,{status,headers:{...headers,...extra}});
const html=s=>response('<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Acting UK | Review</title><style>body{max-width:680px;margin:auto;background:#e6eff0;color:#193548;font:18px/1.55 system-ui;padding:24px;overflow-wrap:anywhere}button{font:inherit;background:#fff;padding:12px;margin:6px;border:1px solid #97602c;color:#193548}</style><main>'+s+'</main></html>',200,{'Content-Type':'text/html;charset=utf-8'});
async function handle(r,e,ctx){
  const u=new URL(r.url);
  check(u.origin===e.BASE,403);
  if(u.pathname==='/ready' && r.method==='GET'){
    check(e.ENABLED==='yes' && e.DISPATCH_TOKEN && e.EDITOR_EMAIL && e.ACCESS_AUD && e.ACCESS_ISSUER && e.FROM && e.EMAIL && e.DB,503);
    await e.DB.prepare('SELECT id FROM reviews LIMIT 1').first();
    return response(JSON.stringify({intake:'actinguk-reviewed-v1'}),200,{'Content-Type':'application/json'});
  }
  if(u.pathname==='/submit'){
    check(e.ENABLED==='yes',503);
    check(r.headers.get('Origin')===origin,403);
    if(r.method==='OPTIONS')return response(null,204);
    check(r.method==='POST' && r.headers.get('Content-Type')==='application/json' && Number(r.headers.get('Content-Length')||Infinity)<=24000,400);
    check(e.DISPATCH_TOKEN && e.EDITOR_EMAIL && e.ACCESS_AUD && e.ACCESS_ISSUER && e.FROM,503);
    const now=Date.now();
    const bucket=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',encode(Math.floor(now/hour)+'|'+r.headers.get('cf-connecting-ip'))))).join('.');
    const {n}=await sql(e,'INSERT INTO limits VALUES (?,1,?) ON CONFLICT(bucket) DO UPDATE SET n=n+1 RETURNING n',bucket,now+hour).first();
    check(n<=6,429);
    const data=parse(await r.json());
    const id=crypto.randomUUID();
    await sql(e,'INSERT INTO reviews(id,data,created,changed,embargo) VALUES (?,?,?,?,?)',id,JSON.stringify(data),now,now,data.embargo).run();
    try{await e.EMAIL.send(message(e,await get(e,id)).mail);}
    catch{await sql(e,"DELETE FROM reviews WHERE id=? AND state='pending'",id).run();throw 503;}
    return response('Submitted for editorial review.',201);
  }
  const web=/^\/review\/([0-9a-f-]{36})$/.exec(u.pathname);
  let id,decision;
  if(web){
    await verify(r.headers.get('Cf-Access-Jwt-Assertion'),e,true);
    id=web[1];
    const row=await get(e,id);
    check(row,404);
    if(r.method==='GET'){
      const buttons=Object.entries(choices).filter(([k])=>!u.searchParams.has('choice')||k===u.searchParams.get('choice')).map(([k,v])=>'<button name="decision" value="'+k+'">Confirm '+escape(v)+'</button>').join('');
      return html('<h1>Editorial review</h1>'+message(e,row).preview+'<strong>Status: '+escape(row.state)+'</strong>'+(['pending','later'].includes(row.state)?'<form method="post">'+buttons+'</form>':''));
    }
    check(r.method==='POST' && r.headers.get('origin')===e.BASE,403);
    decision=(await r.formData()).get('decision');
  }else{
    check(u.pathname==='/action' && r.method==='POST',405);
    check(e.PROVIDER_ID,403);
    const auth=r.headers.get('Action-Authorization')||r.headers.get('Authorization')||'';
    check(auth.startsWith('Bearer '),401);
    await verify(auth.slice(7),e);
    ({id,decision}=await r.json());
  }
  check(typeof id==='string' && typeof decision==='string');
  const result=await decide(e,id,decision);
  if(decision==='approve')ctx.waitUntil(get(e,id).then(row=>processRow(e,row)));
  return web?html('<h1>'+escape(result)+'</h1>'):response('',200,{'CARD-ACTION-STATUS':result});
}

export default {
  async fetch(r,e,ctx){
    try{return await handle(r,e,ctx);}
    catch(error){
      const code=Number.isInteger(error)?error:500;
      const text=code===409?'Decision already recorded or expired.':code===400?'Check submission details.':'Request could not be completed.';
      return response(text,code,{'CARD-ACTION-STATUS':text});
    }
  },
  async scheduled(event,e){
    const now=Date.now();
    await sql(e,'DELETE FROM limits WHERE expires<?',now).run();
    await sql(e,'DELETE FROM reviews WHERE created<? OR (state IN (\'rejected\',\'live\') AND changed<?)',now-90*24*hour,now-7*24*hour).run();
    const rows=await sql(e,"SELECT * FROM reviews WHERE (state='later' AND reminder<=?) OR (state='approved' AND embargo<=?) OR (state IN ('sending','queued') AND changed<?) ORDER BY changed LIMIT 8",now,now,now-4*60000).all();
    for(const row of rows.results){
      try{
        if(['sending','queued'].includes(row.state)){
          const {article}=JSON.parse(row.data);
          const url=origin+'/'+article.section+'/submission-'+row.id+'.html';
          const live=await fetch(url,{redirect:'manual'});
          const published=live.ok && (await live.text()).includes('href="'+url+'"');
          if(!published && row.changed>now-hour)continue;
          await e.EMAIL.send({from:e.FROM,to:e.EDITOR_EMAIL,subject:'Acting UK | '+(published?'Live':'Publication needs attention')+' | '+article.title,
            text:published?url:'Publication not confirmed. Review '+row.id+' in GitHub Actions. No automatic second publication.'});
          await sql(e,'UPDATE reviews SET state=?,changed=? WHERE id=?',published?'live':'attention',now,row.id).run();
        }else await processRow(e,row);
      }catch{console.error('Review task failed',row.id);}
    }
  }
};
