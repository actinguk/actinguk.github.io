import {test} from 'node:test';
import assert from 'node:assert/strict';
import {renderHomeEdition} from './render-home-edition.mjs';
const frame='<section><nav>Find auditions</nav><!-- call-sheet:edition:start -->OLD<!-- call-sheet:edition:end --></section>';
const make=(id,date,section='news',extra={})=>({url:'/'+section+'/'+id+'.html',date,title:'Title & '+id,description:'Verified description',...extra});
test('latest edition is built from the index; no old card or unsafe markup survives',()=>{
 const index={articles:[make('old-one','2026-12-03'),...Array.from({length:3},(_,i)=>make('news-'+i,'2026-12-04')),...Array.from({length:3},(_,i)=>make('fringe-'+i,'2026-12-04','london-fringe-theatre',{fringePickNote:'Check the staging <and> cast'}))]};
 const html=renderHomeEdition(frame,index);
 assert.match(html,/4th December 2026/);
 assert.match(html,/<h2><a href="\/news\/news-2\.html">Title &amp; news-2/);
 assert.match(html,/Check the staging &lt;and&gt; cast/);
 assert.equal(html.match(/<li>/g).length,8);
 assert.doesNotMatch(html,/OLD|old-one/);
 assert.match(html,/Find auditions/);
 assert.equal(renderHomeEdition(html,index),html);
});
test('the edition advances cleanly through partial batches without inventing stories',()=>{
 const run=index=>renderHomeEdition(frame,{articles:index});
 const a=run([make('yesterday','2026-12-04'),make('only-fringe','2026-12-05','london-fringe-theatre')]);
 assert.match(a,/5th December 2026/);
 assert.match(a,/only-fringe\.html/);
 assert.match(a,/<h2><a href="\/news\/yesterday\.html"/);
 assert.match(a,/<time class="call-sheet-label" datetime="2026-12-04"/);
 const b=run([make('yesterday','2026-12-04'),make('only-fringe','2026-12-05','london-fringe-theatre'),make('todays-news','2026-12-05')]);
 assert.match(b,/<h2><a href="\/news\/todays-news\.html"/);
 assert.doesNotMatch(b,/yesterday\.html/);
 assert.doesNotMatch(run([make('fringe-alone','2026-12-05','london-fringe-theatre')]),/<article class="call-sheet-lead/);
 assert.match(run([]),/No edition/);
 assert.throws(()=>renderHomeEdition('<div>not an edition</div>',{articles:[]}),/markers/);
});

test('a credited photo never makes an older story displace the latest Industry News',()=>{
 const older=make('has-photo','2026-12-05','news',{image:{src:'https://example.org/image.jpg',credit:'Photographer',width:900,height:600,alt:'Photo'}});
 const latest=make('no-photo-yet','2026-12-05');
 const outOfOrder=make('historical-entry','2026-12-04');
 const html=renderHomeEdition(frame,{articles:[older,latest,outOfOrder]});
 assert.match(html,/<article class="call-sheet-lead call-sheet-lead-text">/);
 assert.match(html,/<h2><a href="\/news\/no-photo-yet\.html"/);
 assert.doesNotMatch(html,/image\.jpg|historical-entry\.html/);
});
