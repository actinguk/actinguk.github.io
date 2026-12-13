import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {parse} from './worker.mjs';

const id=process.env.ACTINGUK_APPROVED_ID;
if(!/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(id))throw Error('Invalid approval ID');
const input=JSON.parse(process.env.APPROVED_ARTICLE);
const {article}=parse({...input,name:'Editorial review',email:'editor@example.invalid',story:input.paragraphs.join('\n')});
if(JSON.stringify(input)!==JSON.stringify(article))throw Error('Unexpected fields or content');
const date=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/London'}).format();
const hash=s=>createHash('sha256').update(s).digest('hex').slice(0,28);
const subjectKey='submission-'+hash(article.title.toLowerCase());
const draft={...article,date,slug:'submission-'+id,subjectKey,developmentKey:hash(article.source)};
const dir=path.join(process.argv[2],date);
fs.mkdirSync(dir,{recursive:true});
fs.writeFileSync(path.join(dir,'approved.json'),JSON.stringify([draft]));
