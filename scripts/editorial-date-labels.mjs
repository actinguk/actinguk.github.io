const monthYear = new Intl.DateTimeFormat('en-GB', {timeZone:'UTC', month:'long', year:'numeric'});
export function ordinalDateLabel(iso) {
  const n = Number(iso.slice(8, 10));
  const suffix = n % 100 >= 11 && n % 100 <= 13 ? 'th' : ({1:'st',2:'nd',3:'rd'}[n % 10] ?? 'th');
  return n + suffix + ' ' + monthYear.format(new Date(iso + 'T12:00:00Z'));
}
