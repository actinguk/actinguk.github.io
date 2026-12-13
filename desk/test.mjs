import {test} from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import {generateKeyPairSync,sign} from 'node:crypto';
import worker,{parse,decide,message,processRow} from './worker.mjs';
const db=new DatabaseSync(':memory:');
db.exec(readFileSync(new URL('schema.sql',import.meta.url),'utf8'));
const mailbox=[],jobs=[];
const env={EDITOR_EMAIL:'desk@example.invalid',ENABLED:'yes',BASE:'https://desk.actinguk.com',FROM:'desk@actinguk.com',ACCESS_AUD:'web',ACCESS_ISSUER:'https://example.invalid',
  TENANT_ID:'test',APP_ID:'client',EDITOR_OID:'me',PROVIDER_ID:'provider',DISPATCH_TOKEN:'test',
  EMAIL:{send:m=>mailbox.push(m)},DB:{prepare:q=>({bind:(...a)=>({
    run:()=>({meta:db.prepare(q).run(...a)}),first:async()=>db.prepare(q).get(...a),all:()=>({results:db.prepare(q).all(...a)})
  })})}};
const story='This is a fictional local test of a stage announcement for the editor only. '.repeat(7)+'\n'+
  'This article must never be published on the public website. '.repeat(8);
const data={title:'Imaginary players </script><img>',description:'A fictional test of the production desk',category:'Production',
  source:'https://example.invalid/test',name:'Contact',email:'private@example.invalid',story};
const {privateKey,publicKey}=generateKeyPairSync('rsa',{modulusLength:2048});
const key={...publicKey.export({format:'jwk'}),kid:'test'};
const b=x=>Buffer.from(JSON.stringify(x)).toString('base64url');
function token(overrides={}){
  const body=b({alg:'RS256',kid:'test'})+'.'+b({iss:'https://login.microsoftonline.com/test/v2.0',aud:'client',oid:'me',tid:'test',
    azp:'48af08dc-f6d2-435f-b2a7-069abd99c086',scp:'Review.Decide',exp:Date.now()/1000+100,...overrides});
  return body+'.'+sign('sha256',Buffer.from(body),privateKey).toString('base64url');
}
global.fetch=async(url,opts)=>{
  if(url.includes('/keys')||url.includes('/certs'))return Response.json({keys:[key]});
  assert.ok(url.endsWith('/approved-story.yml/dispatches'));
  jobs.push(JSON.parse(opts.body));return new Response(null,{status:204});
};
const waits=[];
const call=(path,opts={})=>worker.fetch(new Request(env.BASE+path,opts),env,{waitUntil:p=>waits.push(p)});
async function submit(){
  const body=JSON.stringify(data);
  const r=await call('/submit',{method:'POST',headers:{origin:'https://actinguk.com','Content-Type':'application/json','Content-Length':String(Buffer.byteLength(body))},body});
  assert.equal(r.status,201);
  return db.prepare('select * from reviews order by rowid desc').get();
}
const action=(id,decision,jwt=token())=>call('/action',{method:'POST',headers:{Authorization:'Bearer '+jwt},body:JSON.stringify({id,decision})});
test('reject invalid submissions, unknown section and invalid embargo',()=>{
  for(const patch of [{category:'Spam'},{source:'javascript:alert(1)'},{embargo:'whenever'},{story:'too short'},{category:'London fringe'}])
    assert.throws(()=>parse({...data,...patch}));
});
test('private delivery, escaped content and read-only preview',async()=>{
  const row=await submit();
  assert.equal(mailbox[0].to,'desk@example.invalid');
  assert.ok(!mailbox[0].html.includes('</script><img>'));
  assert.equal(message(env,row).card.actions.length,4);
  const path='/review/'+row.id+'?choice=approve';
  assert.equal((await call(path)).status,401);
  assert.equal((await call(path,{headers:{'Cf-Access-Jwt-Assertion':token({iss:env.ACCESS_ISSUER,aud:'web',email:mailbox[0].to})}})).status,200);
  assert.equal((await call('/action')).status,405);
  assert.equal((await action(row.id,'approve',token({oid:'someone'}))).status,403);
  assert.equal((await action(row.id,'approve',token({exp:1}))).status,401);
  assert.equal(jobs.length,0);
});
test('later, reminder, then decline permanently',async()=>{
  const row=await submit();
  assert.equal((await action(row.id,'later')).status,200);
  db.prepare('UPDATE reviews SET reminder=1 WHERE id=?').run(row.id);
  await worker.scheduled({},env);
  assert.match(mailbox.at(-1).subject,/Reminder/);
  assert.equal((await action(row.id,'reject')).status,200);
  assert.equal((await action(row.id,'approve')).status,409);
  assert.equal(jobs.length,0);
});
test('concurrent approvals, no private fields in dispatch',async()=>{
  const {id}=await submit();
  const results=await Promise.all([action(id,'approve'),action(id,'approve')]);
  await Promise.all(waits);
  assert.deepEqual(results.map(r=>r.status).sort(),[200,409]);
  assert.equal(jobs.length,1);
  assert.ok(!JSON.stringify(jobs).includes(data.email));
});
test('enforce embargo before dispatch and resume on schedule',async()=>{
  const row=await submit();
  db.prepare('UPDATE reviews SET embargo=? WHERE id=?').run(Date.now()+60000,row.id);
  await decide(env,row.id,'approve');
  await worker.scheduled({},env);
  assert.equal(jobs.length,1);
  db.prepare('UPDATE reviews SET embargo=0 WHERE id=?').run(row.id);
  await worker.scheduled({},env);
  assert.equal(jobs.length,2);
});
test('publication confirmation waits for the canonical page',async()=>{
  const row=db.prepare("select * from reviews where state='queued' limit 1").get();
  db.prepare('UPDATE reviews SET changed=? WHERE id=?').run(Date.now()-10*60000,row.id);
  global.fetch=async()=>new Response('Page not found',{status:404});
  await worker.scheduled({},env);
  const state=()=>db.prepare('SELECT state FROM reviews WHERE id=?').get(row.id).state;
  assert.equal(state(),'queued');
  global.fetch=async url=>new Response('<link rel="canonical" href="'+url+'">');
  await worker.scheduled({},env);
  assert.equal(state(),'live');
  assert.match(mailbox.at(-1).subject,/Live/);
});
test('no service before provisioning',async()=>{
  const r=await worker.fetch(new Request(env.BASE+'/ready'),{...env,ENABLED:'no'});
  assert.equal(r.status,503);
});
