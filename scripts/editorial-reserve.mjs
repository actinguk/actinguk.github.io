import fs from 'node:fs';
import path from 'node:path';
const MAX_DAYS=14, DAY=86400000;
function stamp(s){
 if(typeof s!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(s))return NaN;
 const n=Date.parse(s+'T00:00:00Z');
 return Number.isFinite(n)&&new Date(n).toISOString().slice(0,10)===s?n:NaN;
}
export function reserveToDraft(item,folder,day){
 if(!item||typeof item!=='object'||Array.isArray(item))throw Error('Expected a reserve story object');
 if(Object.hasOwn(item,'date'))throw Error('Reserve record must omit publication date');
 const {verifiedOn,publishFrom,expiresOn,...draft}=item;
 const [v,f,e,d]=[verifiedOn,publishFrom,expiresOn,day].map(stamp);
 if(![v,f,e,d].every(Number.isFinite)||verifiedOn!==folder||v>f||f>e||e-v>MAX_DAYS*DAY)throw Error('Invalid reserve verification, release or expiry window');
 if(d<f||d>e)return null;
 if(Object.hasOwn(draft,'deadline')||Object.hasOwn(draft,'applicationUrl')||/casting|audition/i.test(draft.category||''))throw Error('Casting and auditions not eligible for reserve promotion');
 if(draft.section==='london-fringe-theatre'&&(!Number.isFinite(stamp(draft.endDate))||draft.endDate<expiresOn))throw Error('Fringe reserve must expire by verified show end date');
 if(draft.endDate!==undefined&&(!Number.isFinite(stamp(draft.endDate))||draft.endDate<expiresOn))throw Error('Reserve must expire by event end date');
 return {...draft,date:day};
}
export function readReserve(root,day,note=console.error){
 if(!root||!fs.existsSync(root))return [];
 if(!fs.lstatSync(root).isDirectory())throw Error('Invalid reserve directory');
 const d=stamp(day);
 if(!Number.isFinite(d))throw Error('Invalid London publication date');
 const ready=[];
 for(const folder of fs.readdirSync(root,{withFileTypes:true}).filter(x=>x.isDirectory()).map(x=>x.name).sort()){
  const age=d-stamp(folder);
  if(!Number.isFinite(age)||age<0||age>MAX_DAYS*DAY)continue;
  const location=path.join(root,folder);
  for(const name of fs.readdirSync(location,{withFileTypes:true}).filter(x=>x.isFile()&&/^[a-z0-9-]+\.json$/.test(x.name)).map(x=>x.name).sort()){
   const file=path.join(location,name),label='reserve/'+folder+'/'+name;
   let batch;
   try{
    const st=fs.lstatSync(file);
    if(!st.isFile()||st.size>128000)throw Error('Invalid reserve file');
    batch=JSON.parse(fs.readFileSync(file,'utf8'));
    if(!Array.isArray(batch)||batch.length>12)throw Error('Expected at most 12 reserve stories');
   }catch(err){note('REJECT',label,err.message);continue;}
   for(const item of batch){
    try{const draft=reserveToDraft(item,folder,day);if(draft)ready.push({label,draft,expiresOn:item.expiresOn});}
    catch(err){note('REJECT',label,err.message);}
   }
  }
 }
 return ready.sort((a,b)=>a.expiresOn<b.expiresOn?-1:a.expiresOn>b.expiresOn?1:0);
}
