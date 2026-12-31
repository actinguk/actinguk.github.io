import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('regional_opportunities', ROOT/'scripts/regional_opportunities.py')
regional = importlib.util.module_from_spec(spec)
spec.loader.exec_module(regional)

class RegionalTests(unittest.TestCase):
    def test_reviewed_locales_and_resources(self):
        parents, resources, copies, _ = regional.model(ROOT)
        self.assertEqual(len(parents), 25)
        self.assertEqual(set(copies), set(regional.LANG))
        self.assertEqual(parents['glasgow'], 'scotland')
        self.assertEqual(parents['edinburgh'], 'scotland')
        self.assertEqual(parents['dundee'], 'scotland')
        self.assertEqual(parents['aberdeen'], 'scotland')
        self.assertEqual(len({regional.route_for(k, parents) for k in parents}), len(parents))
        self.assertTrue(all(len(r)>=2 for r in resources.values()))

    def test_exact_mapping_and_ancestors(self):
        parents, _, _, lookup = regional.model(ROOT)
        records = [
            {'kind':'casting','location':'Glasgow','id':'one'},
            {'kind':'job','location':'Dundee, Glasgow and Scottish tour','id':'two'},
            {'kind':'casting','location':'Remote','id':'three'},
            {'kind':'casting','location':'Unknown Glasgow suburb','id':'four'},
        ]
        direct, members = regional.area_members(records, parents, lookup)
        self.assertEqual(direct['glasgow'], {'one','two'})
        self.assertEqual(members['scotland'], {'one','two'})
        self.assertEqual(members['dundee'], {'two'})
        self.assertEqual(members['edinburgh'], set())
        self.assertEqual(members['uk'], {'one','two'})

    def test_entry_idempotent(self):
        example = '<main><p class="lead">Existing content</p><p>Keep</p></main>'
        out = regional.insert_entry(example, 'fr', 'Régions')
        self.assertIn('href="/fr/regional-casting/"', out)
        self.assertEqual(regional.insert_entry(out,'fr','Régions'),out)
        self.assertEqual(out.replace('<p class="regional-contextual-link"><a href="/fr/regional-casting/">Régions</a></p>',''),example)

    def test_expiry_and_malformed(self):
        def card(i, deadline):
            return f'<article id="{i}" data-job-kind="casting" data-job-expires="{deadline}"><details><summary><span class="opportunity-head"><strong>Role</strong></span><span class="opportunity-meta">Paid</span></summary></details></article>'
        raw='<section id="paid-opportunities">'+card('live','2027-01-01T12:00:00Z')+card('expired','2026-12-29T12:00:00Z')+card('unknown','2027-01-01T12:00:00Z')+'</section>'
        x=regional.card_data(raw,'2026-12-30T12:00:00Z',{'live':'Glasgow','expired':'London'},'en',lambda a,b:a)
        self.assertEqual(set(x),{'live'})
        self.assertEqual(x['live'][-1],'Glasgow')

    def test_regional_cards_use_full_jobs_board_and_direct_links(self):
        parents, resources, copy, _ = regional.model(ROOT)
        id_='scottish-opera-production-technician'
        source='https://www.scottishopera.org.uk/vacancies/production-technician/'
        def card(i,kind,cutoff,closing=''):
            return (f'<article class="tile opportunity-card" id="{i}" data-job-kind="{kind}" data-job-expires="{cutoff}" {closing}>'
                    '<details class="opportunity-details"><summary>Production Technician</summary>'
                    '<div class="opportunity-body"><p>Details</p><a class="opportunity-apply" href="https://old.example/">Apply</a></div>'
                    '</details></article>')
        now='2026-12-31T11:30:00Z'
        cards={id_:('2027-01-07T12:00:00Z','job','Production Technician','Paid','Glasgow')}
        members={k:set() for k in parents};members['glasgow'].add(id_)
        shell='<body><header></header><main><section id="paid-opportunities"><h2>Jobs: <span data-job-count-for="paid">3</span></h2><div data-job-filters><button data-job-filter="job">Jobs: <span data-job-count-for="job">3</span></button></div><div id="paid-opportunity-grid">'+card(id_,'job','2027-01-07T12:00:00Z')+card('other','job','2027-01-15T12:00:00Z')+'</div></section></main><footer></footer></body>'
        for locale in regional.LANG:
            raw=regional.render_page('glasgow',locale,parents,resources,copy[locale],shell,cards,members,members,'2026-12-31',{id_:source},now)
            self.assertIn('class="regional-current-area" aria-current="location"',raw)
            self.assertIn('class="opportunity-details"',raw)
            self.assertIn('href="'+source+'" target="_blank" rel="noopener noreferrer">Apply',raw)
            self.assertIn('data-job-count-for="paid">1</span>',raw)
            self.assertIn('data-job-count-for="job">1</span>',raw)
            self.assertNotIn('id="other"',raw)
            self.assertNotIn('/casting-opportunities/#'+id_,raw)
            self.assertIn('/assets/opportunities.css',raw)

    def test_filter_counts_urgency_only_real_casting_deadline(self):
        now='2026-12-31T11:30:00Z'
        urls={str(i):'https://example.org/job/'+str(i) for i in range(10)}
        def card(i):
            return f'<article id="{i}" data-job-kind="casting" data-job-expires="2027-01-01T12:00:00Z" data-job-closing="{"true" if i==0 else "false"}"><a class="opportunity-apply" href="https://example.org/">Apply</a></article>'
        raw='<section id="paid-opportunities"><span data-job-count-for="paid">10</span><span data-job-count-for="casting">10</span><span data-job-count-for="job">10</span><span data-job-count-for="closing48">10</span>'+''.join(card(i) for i in range(10))+'</section>'
        out=regional.filtered_board(raw,set(urls),urls,now)
        self.assertEqual(out.count('<article '),10)
        self.assertIn('data-job-count-for="paid">10</span>',out)
        self.assertIn('data-job-count-for="casting">10</span>',out)
        self.assertIn('data-job-count-for="job">0</span>',out)
        self.assertIn('data-job-count-for="closing48">1</span>',out)

if __name__ == '__main__': unittest.main()
