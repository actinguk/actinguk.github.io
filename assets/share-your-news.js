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
