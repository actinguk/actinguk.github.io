import fs from 'node:fs';
import {fringeSchedule,publicEditorialRows,londonDay} from '../fringe-schedule.mjs';
const day=londonDay();
const index=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
console.log(JSON.stringify(fringeSchedule(publicEditorialRows(index,day),day)));
