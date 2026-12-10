import argparse, concurrent.futures as cf, json, statistics, time, urllib.request
from pathlib import Path
LANGS={'de':'German','fr':'French','es':'Spanish','ko':'Korean','zh-cn':'Simplified Chinese','ja':'Japanese','it':'Italian','uk':'Ukrainian'}
SAMPLES={
 'calendar_casting':'Expect talks, workshops and networking, not castings.',
 'calendar_access':'The ICA is wheelchair-accessible; LSFF says Erased Tapes is not.',
 'article_casting':'Neither premiere is a casting announcement.',
 'article_sale':'Tickets for both galas are due to go on sale on Monday 18th January at 10am, two days before the full programme is announced.'
}
def one(item, base, max_tokens):
 code,name=item
 prompt=f'Translate each string separately from British English into idiomatic {name}. Return one JSON object with exactly the same keys and no commentary. Preserve every fact, negation, venue name, time and date. Do not add facts.\n'+json.dumps(SAMPLES,ensure_ascii=False)+'\n/no_think'
 req=urllib.request.Request(base.rstrip('/')+'/v1/chat/completions',data=json.dumps({'messages':[{'role':'user','content':prompt}],'chat_template_kwargs':{'enable_thinking':False},'temperature':0.05,'seed':42,'max_tokens':max_tokens,'stream':False}).encode(),headers={'Content-Type':'application/json'})
 t=time.monotonic()
 with urllib.request.urlopen(req,timeout=110) as response: out=json.load(response)
 content=out['choices'][0]['message']['content'] or ''
 content=content.strip().removeprefix('```json').removeprefix('```').removesuffix('```').strip()
 try: parsed=json.loads(content)
 except ValueError: parsed=None
 valid=isinstance(parsed,dict) and parsed.keys()==SAMPLES.keys() and all(isinstance(v,str) and v.strip() for v in parsed.values())
 return code,{'seconds':round(time.monotonic()-t,2),'valid_structure':valid,'translation':parsed if valid else content,'usage':out.get('usage'),'timings':out.get('timings')}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',default='http://127.0.0.1:18766');p.add_argument('--parallel',type=int,default=2);p.add_argument('--max-tokens',type=int,default=370);a=p.parse_args()
 t=time.monotonic(); results={}
 with cf.ThreadPoolExecutor(max_workers=a.parallel) as e:
  futures={e.submit(one,item,a.base,a.max_tokens):item[0] for item in LANGS.items()}
  for f in cf.as_completed(futures):
   code=futures[f]
   try: _,results[code]=f.result()
   except Exception as ex: results[code]={'error':repr(ex)}
   print(code,json.dumps(results[code],ensure_ascii=False),flush=True)
 r={'elapsed_seconds':round(time.monotonic()-t,2),'parallel':a.parallel,'samples':SAMPLES,'results':results}
 Path('results.json').write_text(json.dumps(r,indent=2,ensure_ascii=False))
 print('WALL',r['elapsed_seconds'])
