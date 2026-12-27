"""Fail editorial preflight when a new category could hold an entire translated desk."""
import json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
I18N=ROOT/'scripts/i18n'
data=ROOT/'news/editorial-index.json'
articles=json.loads(data.read_text())['articles']
cats={r['category'] for r in articles}
model=json.loads(subprocess.check_output(['node',str(I18N/'fringe-schedule-data.mjs'),str(data)],text=True))
calendar={r['category'] for k in ('wk','later','unknown','opening','closing') for r in model[k]}
for p in sorted(I18N.glob('archive-categories.*.json')):
    a=json.loads(p.read_text()); missing={c for c in cats if not a.get(c)}
    assert not missing,(p.name,sorted(missing))
for p in sorted((I18N/'fringe-calendar-reviewed').glob('fringe-calendar.*.json')):
    a=json.loads(p.read_text())['categories']; missing={c for c in calendar if not a.get(c)}
    assert not missing,(p.name,sorted(missing))
print('All eight translated archive and fringe-calendar category dictionaries cover current articles.')
