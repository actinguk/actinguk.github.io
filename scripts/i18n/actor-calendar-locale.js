/* Proposed drop-in upgrade to /assets/actor-calendar.js;
 * English filter behavior is unchanged when data-status labels are absent. */
(() => {
  const form=document.querySelector('.calendar-filters');
  const select=form?.querySelector('[data-calendar-type]');
  const past=form?.querySelector('[data-calendar-past]');
  const count=form?.querySelector('[role="status"]');
  if(!select||!past||!count)return;
  const dateParts=new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/London',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
  const parts=Object.fromEntries(dateParts.map(x=>[x.type,x.value]));
  const today=parts.year+'-'+parts.month+'-'+parts.day;
  const months=[...document.querySelectorAll('.calendar-month')];
  const links=new Map([...document.querySelectorAll('[data-month-link]')].map(a=>['month-'+a.dataset.monthLink,a]));
  let rules,numbers;
  try{
    const locale=document.documentElement.lang||'en-GB';
    rules=new Intl.PluralRules(locale);
    numbers=new Intl.NumberFormat(locale);
  }catch{}
  function render(){
    let n=0;
    for(const month of months){
      let total=0;
      for(const row of month.querySelectorAll('.calendar-event')){
        row.hidden=(!past.checked&&row.dataset.until<today)||(select.value!=='all'&&row.dataset.type!==select.value);
        if(!row.hidden)total++;
      }
      n+=total;month.hidden=!total;
      if(links.has(month.id))links.get(month.id).hidden=!total;
    }
    const f=n?(form.getAttribute('data-status-'+(rules?.select(n)||'other'))||form.getAttribute('data-status-other')):form.getAttribute('data-status-empty');
    count.textContent=f?f.replace('{count}',numbers?.format(n)||String(n)):n?n+' '+(n===1?'entry':'entries'):'No matching upcoming dates. Try another category or include past dates.';
  }
  select.addEventListener('change',render);
  past.addEventListener('change',render);
  form.hidden=false;
  render();
})();
