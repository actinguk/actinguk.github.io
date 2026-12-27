"""PRIVATE PREVIEW ONLY. Never called by the production Pages workflow.
Creates offline, inert visual test placements: no AdSense code, no ad requests.
"""
import json,re,sys
from pathlib import Path
from affiliate_placements import Content
SITE=Path(sys.argv[1])
# Choose an early complete thought / section boundary, not an audio control or CTA.
PAGES=[
 ("guides/should-actors-keep-their-natural-accent.html",2,"The voice you brought with you"),
 ("guides/how-to-prepare-for-an-audition-in-english.html",2,"Preparing for an audition in English"),
 ("guides/self-tape-editing-and-compression.html",2,"The invisible edit: self-tapes"),
 ("guides/acting-without-drama-school.html",3,"Acting without drama school"),
 ("guides/cost-of-starting-acting.html",3,"The cost of starting acting"),
 ("guides/spotlight-membership.html",4,"Spotlight membership"),
 ("voice-acting-jobs/voice-acting-pay-uk.html",2,"Voice acting pay in the UK"),
 ("voice-acting-jobs/video-game-voice-acting.html",3,"Video game voice acting"),
 ("voice-acting-jobs/hitchcock-blackmail-1929-history-of-voice-acting.html",2,"Hitchcock's Blackmail and the talkies"),
 ("voice-acting-jobs/ai-voice-cloning-performer-rights-uk.html",3,"AI voice cloning and performer rights"),
]
CSS=""".adsense-layout-preview{margin:1.6rem auto 1.8rem 0;width:100%;max-width:600px;box-sizing:border-box;font-family:Arial,sans-serif;color:#304753;clear:both}.adsense-layout-preview .preview-ad-unit{position:relative;background:#f6f7f7;border:1px solid #c6d0d3;min-height:182px;display:flex;align-items:center;gap:20px;padding:19px;box-sizing:border-box;max-width:100%;overflow:hidden}.adsense-layout-preview .preview-ad-badge{position:absolute;right:4px;top:4px;background:#fff;color:#526672;font:10px Arial;padding:2px 4px;border:1px solid #c6d0d3}.adsense-layout-preview .preview-art{display:grid;place-items:center;flex:0 0 37%;aspect-ratio:1.4;background:linear-gradient(140deg,#d9e7e9,#c4d5da);color:#526d76;border-radius:3px;font:700 16px/1.3 Arial;text-align:center;min-width:0}.adsense-layout-preview .preview-copy{flex:1;min-width:0}.adsense-layout-preview .preview-copy strong{font:700 20px/1.2 Arial;color:#263b45;display:block;margin:0 0 10px}.adsense-layout-preview .preview-copy p{font:14px/1.4 Arial;color:#435d6a;margin:0 0 10px}.adsense-layout-preview .preview-button{display:inline-block;padding:8px 12px;background:#466a80;color:white;font:700 12px Arial;border-radius:3px}.adsense-layout-preview .preview-brand{font:11px Arial;color:#697c85;margin-bottom:6px;display:block}@media(max-width:767px){.adsense-layout-preview{margin-inline:auto}}@media(max-width:520px){.adsense-layout-preview{max-width:336px}.adsense-layout-preview .preview-ad-unit{min-height:250px;padding:15px;flex-direction:column;align-items:stretch;gap:10px}.adsense-layout-preview .preview-art{flex:none;aspect-ratio:3/1}.adsense-layout-preview .preview-copy strong{font-size:18px;margin-bottom:6px}.adsense-layout-preview .preview-copy p{font-size:13px;margin-bottom:8px}}"""
(SITE/'assets'/'adsense-layout-preview.css').write_text(CSS)
# Inside the screenshot, simulate only the creative, including a tiny provider-style ad badge.
# The PDF/caption outside the screenshot states it is fictional, inactive, not a Google ad.
HTML='<aside class="adsense-layout-preview" data-preview-only="true" aria-label="Inactive fictional sample creative"><div class="preview-ad-unit"><span class="preview-ad-badge">Ad</span><div class="preview-art">Make time for creativity</div><div class="preview-copy"><span class="preview-brand">Example creative planner</span><strong>Find a little more time for your craft</strong><p>Keep your ideas, rehearsals and projects in one place.</p><span class="preview-button">Learn more</span></div></div></aside>'
for route,num,title in PAGES:
 p=SITE/route; raw=p.read_text()
 assert 'data-affiliate=' not in raw,route
 assert 'adsbygoogle' not in raw,route
 c=Content(raw); paras=[x for x in c.blocks if x[0]=='p']; assert len(paras)>=4,(route,len(paras))
 # Preserve original citation wording but remove competing prose link styling in the mock.
 _,start,end=paras[num-1]
 assert raw[end-4:end]=='</p>',route
 raw=raw[:end]+'\n'+HTML+'\n'+raw[end:]
 c=Content(raw); begin=c.blocks[0][1]; body=raw[begin:c.end]
 body=re.sub(r'<a\b[^>]*>(.*?)</a>',r"\1",body,flags=re.S)
 raw=raw[:begin]+body+raw[c.end:]
 # Remove competing related callouts in the preview; retain the owner’s credited bio text.
 raw=re.sub(r'<aside class="side"[^>]*>.*?</aside>',lambda m:re.sub(r'<a\b[^>]*>(.*?)</a>',r"\1",m[0],flags=re.S) if "data-accent-author-bio" in m[0] else "",raw,flags=re.S)
 raw=raw.replace('</head>','<link rel="stylesheet" href="/assets/adsense-layout-preview.css"></head>',1)
 p.write_text(raw)
print(json.dumps([{"path":"/"+r,"title":t,"afterParagraph":n} for r,n,t in PAGES]))
