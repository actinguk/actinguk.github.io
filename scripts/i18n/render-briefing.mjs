import { readFileSync } from 'node:fs';
import { localizeCalendar } from './original-layout.mjs';
const [file, locale] = process.argv.slice(2);
process.stdout.write(localizeCalendar(readFileSync(file,'utf8'), locale));
