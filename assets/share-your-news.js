(() => {
  const field = id => document.getElementById(id);
  const form = field('pitch');
  const value = id => field(id).value.trim();
  const status = field('status');
  const manual = field('manual');
  function draft() {
    return [value('hold') && 'EMBARGO: ' + value('hold'), value('kind'), value('headline'), value('story'), 'From: ' + value('byline')].filter(Boolean).join('\r\n\r\n');
  }
  function fallback(message) {
    status.textContent = message + ' Copy the text below into an email to actinguk@outlook.com.';
    manual.value = draft();
    manual.hidden = false;
    manual.style.display = 'block';
    manual.select();
  }
  form.oninput = () => {
    field('story').setCustomValidity(value('story') ? '' : 'Please add your news.');
    status.textContent = '';
    manual.style.display = 'none';
  };
  field('copy').onclick = async () => {
    if (!form.reportValidity()) return;
    try {
      await navigator.clipboard.writeText(draft());
      status.textContent = 'Copied. Paste into an email to actinguk@outlook.com and press Send.';
    } catch { fallback('Automatic copying is unavailable.'); }
  };
  form.onsubmit = event => {
    event.preventDefault();
    const subject = 'Acting UK | ' + value('kind') + ' | ' + value('headline');
    const url = 'mailto:actinguk@outlook.com?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(draft());
    if (url.length > 1800) return fallback('This draft is too long for an email link.');
    status.textContent = 'If your email app didn’t open, use Copy submission and email actinguk@outlook.com.';
    location.href = url;
  };
  form.hidden = false;
})();

// Keep the email option available independently of online article intake.
(async () => {
  const base = 'https://desk.actinguk.com';
  if (document.getElementById('pitch')?.dataset.intake !== 'enabled') return;
  const field = id => document.getElementById(id);
  const form = field('pitch');
  try {
    const response = await fetch(base + '/ready', {credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(3500)});
    if (!response.ok || (await response.json()).intake !== 'actinguk-reviewed-v1') return;
  } catch { return; }
  const details = document.createElement('details');
  details.innerHTML = `
    <summary style="cursor:pointer;font-weight:bold;padding:14px 0">Submit a complete article online</summary>
    <p>Use the headline, story and author above. Enter 150–400 words in at least two paragraphs. Keep private details out of the article and summary. Short tips and attachments can still be sent by email.</p>
    <label for="desk-category">Publication category</label>
    <select id="desk-category"><option>Production</option><option>London fringe</option><option>Casting announcement</option><option>Film and television</option><option>Festival</option><option>Industry news</option></select>
    <div id="desk-fringe" hidden>
      <label for="desk-venue">Venue</label><input id="desk-venue" maxlength="120">
      <label for="desk-end">Final performance</label><input type="date" id="desk-end">
    </div>
    <label for="desk-description">Public summary</label><textarea id="desk-description" maxlength="320" rows="3"></textarea>
    <label for="desk-source">Official announcement or event URL</label><input id="desk-source" type="url" maxlength="500" placeholder="https://">
    <label for="desk-email">Contact email (private)</label><input type="email" id="desk-email" maxlength="254" autocomplete="email">
    <label for="desk-hold">Embargo in UTC (optional, up to 60 days)</label><input type="datetime-local" id="desk-hold">
    <p>We store submissions for editorial review for up to 90 days. Approved articles, summaries and source links are public. We retain your email only for editorial contact and correspondence.</p>
    <button type="button" id="desk-send">Submit for review</button>
    <p id="desk-result" role="status"></p>`;
  form.after(details);
  const select=field('desk-category'), button=field('desk-send'), status=field('desk-result');
  select.onchange=()=>{field('desk-fringe').hidden=select.value!=='London fringe';};
  const value=id=>field(id).value.trim();
  const sync=()=>{select.selectedIndex=[0,2,3,4,5][field('kind').selectedIndex];select.onchange();};
  field('kind').addEventListener('change',sync);
  sync();
  button.onclick=async()=>{
    if(button.disabled || !form.reportValidity()) return;
    const story=value('story'), count=story.split(/\s+/).length;
    if(value('hold')){
      status.textContent='For online submission, transfer the embargo above to the UTC field below and clear the original field.';
      return;
    }
    if(count<150 || count>400 || story.split(/\n+/).filter(p=>p.trim()).length<2){
      status.textContent='Please enter 150–400 words in at least two paragraphs. Current word count: '+count;
      return;
    }
    const required=['desk-description','desk-source','desk-email'];
    if(select.value==='London fringe')required.push('desk-venue','desk-end');
    for(const id of required){
      const input=field(id);
      input.required=true;
      if(!input.reportValidity() || !value(id))return;
    }
    if(!value('desk-source').startsWith('https://')){
      status.textContent='Please use an official HTTPS link.';
      return;
    }
    const article={title:value('headline'),story,name:value('byline'),email:value('desk-email'),description:value('desk-description'),
      category:select.value,venue:value('desk-venue'),endDate:value('desk-end'),source:value('desk-source'),
      embargo:value('desk-hold')?value('desk-hold')+'Z':''};
    button.disabled=true;
    status.textContent='Sending…';
    try {
      const res=await fetch(base+'/submit',{method:'POST',credentials:'omit',referrerPolicy:'no-referrer',
        headers:{'Content-Type':'application/json'},body:JSON.stringify(article),signal:AbortSignal.timeout(20000)});
      if(res.status===201){status.textContent='Received for editorial review. Please do not send a second copy by email.';return;}
      status.textContent=res.status===400?'Check the article, official link and dates.':'Online submission is unavailable. Please use the email option above.';
    } catch { status.textContent='Delivery could not be confirmed. Please check with actinguk@outlook.com before resending.'; }
    button.disabled=false;
  };
})();
