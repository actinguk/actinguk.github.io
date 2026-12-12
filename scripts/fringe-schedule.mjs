// Shared, pure schedule for the English and translated London Fringe calendars.
export const route='/london-fringe-theatre/calendar/';
export const londonDay=()=>process.env.ACTINGUK_DAY || new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/London',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
export const isDate=x=>typeof x==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(x)&&Number.isFinite(Date.parse(x+"T12:00:00Z"))&&new Date(x+"T12:00:00Z").toISOString().slice(0,10)===x;
export const https=x=>{try {return new URL(x).protocol==="https:";} catch {return false;}};
export function fringeSchedule(rows,day){
 if(!isDate(day)) throw Error('Invalid London schedule date');
 const end=new Date(Date.parse(day+"T00:00:00Z")+6*86400000).toISOString().slice(0,10);
 const theatre=rows.filter(x=>x.url.startsWith("/london-fringe-theatre/")&&isDate(x.endDate)&&x.endDate>=day&&(!x.startDate||(isDate(x.startDate)&&x.startDate<=x.endDate))&&https(x.source)&&x.venue).sort((a,b)=>a.endDate.localeCompare(b.endDate)||a.title.localeCompare(b.title));
 const wk=theatre.filter(x=>x.startDate&&x.startDate<=end),later=theatre.filter(x=>x.startDate&&x.startDate>end).sort((a,b)=>a.startDate.localeCompare(b.startDate)),unknown=theatre.filter(x=>!x.startDate);
 const opening=wk.filter(x=>x.startDate>=day).sort((a,b)=>a.startDate.localeCompare(b.startDate));
 const closing=theatre.filter(x=>x.endDate<=end&&(!x.startDate||x.startDate<=end));
 return {schema:1,day,end,wk,later,unknown,opening,closing};
}
export function publicEditorialRows(index, day){
 if(!isDate(day)||!Array.isArray(index?.articles)) throw Error('Invalid public editorial index or London date');
 const rows=index.articles.filter(x=>/^\/(?:news|london-fringe-theatre)\/[a-z0-9-]+\.html$/.test(x.url)&&/^\d{4}-\d{2}-\d{2}$/.test(x.date)&&x.date<=day);
 if(new Set(rows.map(x=>x.url)).size!==rows.length)throw Error("Duplicate editorial URL");
 return rows;
}
