import fs from 'node:fs';
const { ordinals } = JSON.parse(fs.readFileSync(new URL('./editorial-dates.json', import.meta.url), 'utf8'));
const monthYear = new Intl.DateTimeFormat('en-GB', {timeZone:'UTC', month:'long', year:'numeric'});
export function ordinalDateLabel(iso) {
  const n = Number(iso.slice(8, 10));
  return ordinals[n - 1] + ' ' + monthYear.format(new Date(iso + 'T12:00:00Z'));
}
