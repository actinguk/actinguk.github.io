(() => {
  const field = id => document.getElementById(id);
  const form = field('pitch'), status = field('status'), picker = field('files');
  const send = form.querySelector('[type=submit]');
  const files = [];
  function show(message) {
    status.textContent = message;
    status.focus();
  }
  function render() {
    field('attachments').replaceChildren(...files.map((file,i) => {
      const row = document.createElement('li'), remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = 'Remove';
      remove.setAttribute('aria-label','Remove '+file.name);
      remove.onclick = () => { files.splice(i,1); render(); };
      row.append(file.name+' · '+Math.ceil(file.size/1024)+' KB ',remove);
      return row;
    }));
  }
  picker.onchange = () => {
    const added = Array.from(picker.files);
    picker.value = '';
    const all = files.concat(added);
    if (all.length>5 || all.reduce((n,f)=>n+f.size,0)>15*1024*1024)
      return show('New files were not added. Choose up to five files totalling 15 MB or less.');
    if (added.some(f=>!f.size || !/\.(jpe?g|png|webp|heic|heif|pdf)$/i.test(f.name)))
      return show('New files were not added. Choose JPEG, PNG, WebP, HEIC, HEIF or PDF files.');
    files.push(...added);
    status.textContent = '';
    render();
  };
  form.onsubmit = async event => {
    event.preventDefault();
    if (send.disabled) return;
    if (!field('story').value.trim()) return show('Please add your message.');
    const data = new FormData(form);
    data.delete('files');
    files.forEach(f=>data.append('files',f));
    send.disabled=true;
    status.textContent='Sending your submission…';
    try {
      const res=await fetch('https://actinguk-news-desk.alo-1877.chatgpt.site/api/submit',{
        method:'POST',body:data,credentials:'omit',referrerPolicy:'no-referrer',redirect:'error'
      });
      const result=await res.json();
      if (res.status===201 && result.message?.includes('Reference ')) {
        form.reset();
        files.length=0;
        render();
        form.hidden=true;
        show(result.message);
        return;
      }
      show(result.message || 'We couldn’t confirm delivery. Your message is still here.');
    } catch {
      show('Delivery couldn’t be confirmed. Your message and attachments are still here. Please try again later.');
    } finally { send.disabled=false; }
  };
  status.textContent='';
  form.hidden=false;
})();
