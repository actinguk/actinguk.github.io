import {test} from 'node:test';
import assert from 'node:assert/strict';
import {renderHomeEdition} from './render-home-edition.mjs';
const frame='<section><nav>Find auditions</nav><!-- call-sheet:edition:start -->OLD<!-- call-sheet:edition:end --></section>';
const make=(id,date,section='news',extra={})=>({url:'/'+section+'/'+id+'.html',date,title:'Title & '+id,description:'Verified description',...extra});
test('latest edition is built from the index; no old card or unsafe markup survives',()=>{
 const index={articles:[make('old-one','2026-12-03'),...Array.from({length:3},(_,i)=>make('news-'+i,'2026-12-04')),...Array.from({length:3},(_,i)=>make('fringe-'+i,'2026-12-04','london-fringe-theatre',{fringePickNote:'Check the staging <and> cast'}))]};
 const html=renderHomeEdition(frame,index);
 assert.match(html,/4th December 2026/);
 assert.match(html,/Title &amp; news-0/);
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
 assert.doesNotMatch(a,/yesterday\.html/);
 assert.match(run([]),/No edition/);
 assert.throws(()=>renderHomeEdition('<div>not an edition</div>',{articles:[]}),/markers/);
});
