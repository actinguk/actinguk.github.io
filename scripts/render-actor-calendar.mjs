import fs from 'node:fs';
import {ordinalDateLabel} from './editorial-date-labels.mjs';
const base='https://actinguk.com', root='/guides/actor-calendar/', dest='guides/actor-calendar';
const input=JSON.parse(fs.readFileSync('content/actor-calendar.json','utf8'));
const labels={apply:'Applications & deadlines',festival:'Festivals',industry:'Industry dates',career:'Career admin',extras:'Paid extras · filming dates'};
const d=s=>new Date(s+'T12:00:00Z');
const valid=s=>/^\d{4}-\d{2}-\d{2}$/.test(s)&&Number.isFinite(+d(s))&&d(s).toISOString().slice(0,10)===s;
const e=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const month=d0=>d(d0).toLocaleDateString('en-GB',{month:'long',year:'numeric',timeZone:'UTC'});
const plus=(s,n)=>new Date(+d(s)+n*86400000).toISOString().slice(0,10);
const time=t=>{const [h,m]=t.split(':').map(Number);return h===12&&m===0?'noon':String(h%12||12)+(m?':'+String(m).padStart(2,'0'):'')+(h<12?' a.m.':' p.m.');};
const dayFile=s=>s+'.html';
const dayURL=s=>root+dayFile(s);
if (!valid(input.checked) || !input.entries.length) throw Error('Calendar needs a valid review date and entries');
const ids=new Set();
const rows=input.entries.toSorted((a,b)=>a.date.localeCompare(b.date)||a.title.localeCompare(b.title));
for (const r of rows) {
 if (ids.has(r.id)||!/^[a-z0-9-]+$/.test(r.id)||!valid(r.date)||!(r.type in labels)||
     (r.previousDate&&(!valid(r.previousDate)||r.previousDate===r.date||!valid(r.revisionDate)||!Number.isInteger(r.sequence)||r.sequence<1))||
     (r.end&&(!valid(r.end)||r.end<r.date))||(r.time&&(!/^([01]\d|2[0-3]):[0-5]\d$/.test(r.time)||r.end))||
     new URL(r.source).protocol!=='https:'||!r.title||!r.summary||!r.whatToDo||!r.whatItIs||!r.whyItMatters||!r.howToApply) throw Error('Invalid calendar entry: '+r.id);
 ids.add(r.id);
}
const byDate=Map.groupBy(rows,r=>r.date), months=Map.groupBy(rows,r=>r.date.slice(0,7));
const desc='UK actors’ dates for applications, festival registration, industry events and freelance deadlines. Each date has a short briefing and official sources.';
const page=(title,description,url,body,js=false)=>{
 const ld=JSON.stringify({'@context':'https://schema.org','@type':js?'CollectionPage':'Article',name:title,url:base+url,inLanguage:'en-GB',dateModified:input.checked,publisher:{'@type':'Organization',name:'Acting UK',url:base+'/'} }).replace(/</g,'\\u003c');
 return `<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${e(title)} | Acting UK</title><meta name="description" content="${e(description)}"><link rel="canonical" href="${base+url}"><meta name="robots" content="index,follow"><meta property="og:title" content="${e(title)}"><meta property="og:description" content="${e(description)}"><meta property="og:url" content="${base+url}"><meta property="og:type" content="${js?'website':'article'}"><link rel="stylesheet" href="/assets/article.css"><link rel="stylesheet" href="/assets/actor-calendar.css?v=2"><script type="application/ld+json">${ld}</script></head>
<body><a class="skip" href="#main">Skip to content</a><header><div class="wrap nav"><a class="logo" href="/">Acting<span> UK</span></a><nav class="navlinks" aria-label="Main navigation"><a href="/news/">Industry news</a><a href="/casting-opportunities/">Casting opportunities</a><a href="/london-fringe-theatre/calendar/">London Fringe</a></nav></div></header>
<main class="wrap actor-calendar" id="main"><nav class="crumb" aria-label="Breadcrumb"><a href="/">Home</a> <span aria-hidden="true">›</span> ${url===root?'<span aria-current="page">Actor calendar</span>':`<a href="${root}">Actor calendar</a> <span aria-hidden="true">›</span> <span aria-current="page">Briefing</span>`}</nav>${body}</main>
<footer class="wrap footer"><a class="logo" href="/">Acting<span> UK</span></a><div><a href="/editorial-policy/">Editorial policy</a> · <a href="/contact/">Contact</a> · <a href="/follow/">Follow</a></div></footer><script src="/assets/analytics.js" defer></script>${js?'<script src="/assets/actor-calendar.js?v=1" defer></script>':''}</body></html>
`;
};
const date=(s)=>`<time datetime="${s}">${ordinalDateLabel(s)}</time>`;
const details=r=>r.end?`Through ${date(r.end)}`:r.time?`${time(r.time)} UK time`:'';
const link=(s,t)=>`<a href="${e(s)}" target="_blank" rel="noopener noreferrer">${e(t)}</a>`;
const hero=(title,lead)=>`<section class="hero calendar-mast"><span class="eyebrow">The Actor’s Paper / Dates that matter</span><h1>${e(title)}</h1><p class="lead">${e(lead)}</p></section>`;
const list=[...months].map(([key,group])=>`<section class="calendar-month" id="month-${key}" aria-labelledby="label-${key}"><h2 id="label-${key}">${month(group[0].date)}</h2><ol class="calendar-days">${group.map(r=>`<li class="calendar-event" data-type="${r.type}" data-until="${r.end||r.date}"><div class="calendar-date">${date(r.date)}</div><div><p class="calendar-badge">${labels[r.type]}${details(r)?' · '+details(r):''}</p><h3><a href="${dayURL(r.date)}#${r.id}">${e(r.title)}</a></h3><p>${e(r.summary)}</p></div></li>`).join('')}</ol></section>`).join('');
const options=Object.entries(labels).map(([k,v])=>`<option value="${k}">${v}</option>`).join('');
const mast=hero('The UK Actor Calendar','When to apply, when to show up, and what each date means for your working life.');
const format=`<p class="calendar-intro">Start with applications if you’re looking for work or developing a show. Festival dates are for planning, not auditions. Dates for paid extras describe filming availability, not cutoffs. Dates checked ${date(input.checked)}. Times are UK local time.</p><p class="calendar-actions"><a class="cta" href="${root}calendar.ics" download="acting-uk-actor-calendar.ics">Download calendar (.ics)</a> <a href="${root}spotlight.html">When to apply to Spotlight</a><a href="${root}year-ahead-2027.html">Read the 2027 actor’s year guide</a><a href="${root}paid-film-extras.html">Find paid film and TV extra work</a><a href="/guides/when-to-update-acting-headshots.html">When to update your headshots</a></p><nav class="calendar-chapters" aria-label="Jump to a month">${[...months].map(([key,group])=>`<a href="#month-${key}" data-month-link="${key}">${month(group[0].date)}</a>`).join('')}</nav><div class="calendar-filters" hidden><label>Show <select data-calendar-type><option value="all">All categories</option>${options}</select></label><label><input type="checkbox" data-calendar-past> Include past dates</label><span role="status" aria-live="polite"></span></div>`;
const watch=`<aside class="calendar-watch"><h2>Dates to watch</h2><p><strong>Spotlight Graduate membership:</strong> the official guidance describes a January cutoff but no exact day is confirmed in this calendar. Ask your course lead for the current intake deadline; the standard Performer route is separate.</p><p><strong>London Film Festival, Greater Manchester Fringe and Belfast International Arts Festival:</strong> check for full 2027 dates and application windows on ${link('https://www.bfi.org.uk/london-film-festival','BFI')}, ${link('https://greatermanchesterfringe.co.uk/','Greater Manchester Fringe')} and ${link('https://belfastinternationalartsfestival.com/','Belfast International Arts Festival')}. We don’t roll old dates forward.</p><p><a href="/casting-opportunities/">See current verified casting opportunities</a></p></aside>`;
fs.mkdirSync(dest,{recursive:true});
const put=(f,s)=>fs.writeFileSync(dest+'/'+f,s);
put('index.html',page('UK Actor Calendar',desc,root,mast+format+list+watch,true));
const screenArt=new Set(['lsff-industry-programme','lsff-festival','glasgow-short-film','flatpack','raindance','encounters','aesthetica-festival']);
const stageArt=new Set(['here4','totnes-festival','creative-curations','2027-08-06-30']);
const art=r=>{
 const asset=r.type==='extras'?'calendar-extras.svg':screenArt.has(r.id)?'diary-cinema.svg':stageArt.has(r.id)?'diary-west-end.svg':'';
 return asset?`<figure class="calendar-illustration"><img src="/assets/${asset}" alt="" width="${r.type==='extras'?1000:960}" height="${r.type==='extras'?360:640}" loading="lazy" decoding="async"><figcaption>Illustration: Acting UK</figcaption></figure>`:'';
};
// Describe the real next step rather than implying every date has an application.
const actionHeadings={
 'lsff-industry-programme':'How to book',
 'actors-pro-expo':'How to book',
 '2026-12-16-2':'How to join',
 '2027-01-31-13':'How to file',
 '2027-01-27-12':'How to sign off',
 '2027-01-11-6':'How to register',
 '2027-03-03-19':'How to register',
 '2027-04-07-22':'How to register',
 '2027-05-24-27':'How to register',
 '2027-02-10-15':'How to register',
 '2027-04-30-24':'How to register',
};
const nextHeading=r=>actionHeadings[r.id]??
 (r.type==='festival'?'How to book':r.type==='industry'?'What to watch for':r.type==='career'?'What to do':'How to apply');
for (const [day,items] of byDate) {
 const label=ordinalDateLabel(day), headline=items.length===1?items[0].title:'Actor briefing: '+label;
 const content=items.map(r=>`<section class="calendar-brief calendar-date-brief" id="${r.id}"><p class="calendar-badge">${labels[r.type]}${details(r)?' · '+details(r):''}</p><h2>${e(r.title)}</h2>${art(r)}<div class="calendar-brief-section"><h3>At a glance</h3><p>${e(r.whatItIs)}</p></div><div class="calendar-brief-section"><h3>Why it might interest you</h3><p>${e(r.whyItMatters)}</p></div><div class="calendar-brief-section"><h3>${nextHeading(r)}</h3><p>${e(r.howToApply)}</p><p>${link(r.source,r.type==='extras'?'Check the official casting call':'Official details and next steps')}</p></div></section>`).join('');
 const moved=rows.filter(r=>r.previousDate===day).map(r=>
  `<p id="${r.id}"><a href="${dayURL(r.date)}#${r.id}">${e(r.title)}: see ${ordinalDateLabel(r.date)}</a></p>`).join('');
 put(dayFile(day),page(headline,items[0].summary,dayURL(day),`<article>${hero(headline,label)}<div class="calendar-briefs">${content}${moved}<p><a href="${root}#month-${day.slice(0,7)}">Back to the calendar</a></p></div></article>`));
}
const spot=hero('When should you apply to Spotlight?','There is no single submission date for every actor. The route you are using determines what to do next.')+`<article class="calendar-briefs"><section class="calendar-brief"><h2>Joining as a Performer</h2><p>Spotlight sets eligibility criteria based on qualifying work, training or an eligible recommendation. Its standard Performer information does not set a single annual intake. Check the route that applies to you and prepare your evidence, rather than waiting for an imagined opening day.</p><p>${link('https://www.spotlight.com/memberships/performers/','Spotlight Performer membership')}</p></section><section class="calendar-brief"><h2>In your final year of training</h2><p>The Graduate scheme is different. Spotlight says it opens in September and has a January deadline, with access through eligible courses. We haven’t confirmed an exact day for the current intake. Ask your course lead for the date and instructions; don’t assume it means the end of January.</p><p>${link('https://app.spotlight.com/help-and-faqs/graduates-faqs/','Spotlight Graduate membership FAQs')}</p></section><section class="calendar-brief"><h2>Self-tapes, the Prize and help with costs</h2><p>Submitting for a specific job means following that brief’s own deadline. The Spotlight Prize is a separate school-nominated scheme, not the Graduate membership application. Spotlight’s industry resources currently describe the bursary as open all year for eligible performers; read the current terms before relying on it.</p><p>${link('https://www.spotlight.com/spotlight-prize/','Spotlight Prize')} · ${link('https://www.spotlight.com/industry-resources/','Spotlight bursary and industry resources')}</p></section></article>`;
put('spotlight.html',page('When should you apply to Spotlight?','Spotlight Performer and Graduate membership, the bursary and role deadlines are separate.',root+'spotlight.html',spot));
const yearTitle='The actor’s year: UK events and deadlines to watch in 2027';
const yearDesc='An action-first guide to the UK acting year, from major festivals to smaller development labs, rehearsed readings and filmmaker meet-ups.';
const dateLink=(id,label)=>{
 const r=rows.find(row=>row.id===id);
 if(!r) throw Error('Year guide refers to an unknown date: '+id);
 return `<a href="${dayURL(r.date)}#${r.id}">${e(label)}</a>`;
};
const yearBody=hero(yearTitle,yearDesc)+`<article class="calendar-briefs">
<section class="calendar-brief"><h2>Start with the opportunity, not the biggest name</h2><p>A festival can be a place to see work, a place to pitch a show, or neither if you’re looking for a paid role this month. We’ve separated confirmed deadlines from events worth attending and organisers to watch. If you need an audition, go straight to <a href="/casting-opportunities/">Casting opportunities</a>; a panel ticket or a festival submission does not put you up for a job.</p></section>
<section class="calendar-brief"><h2>December to March: deadlines before the spring programmes</h2><p>For makers, the first dates worth saving are the 6th of January for ${dateLink('hidden-door-lab','Hidden Door’s paid Edinburgh lab')} and ${dateLink('fuse-application','FUSE in Kingston')}, then the 13th of January for ${dateLink('brighton-bursaries','Brighton Fringe bursaries')}. Totnes wants ${dateLink('totnes-applications','performance-ready work by 14th February')}. By contrast, Hidden Door is asking how you make work and what you want to try, not to see a finished production. Don’t send the same pitch to both.</p><p>For performers without a show to pitch, try the ${dateLink('lsff-festival','London Short Film Festival')} or ${dateLink('actors-pro-expo','Actors Pro Expo')}. For work outside London, look at ${dateLink('unity-up-next','Unity’s Up Next in Liverpool')}, ${dateLink('agor-drysau','Opening Doors in Wales')} and the ${dateLink('glasgow-short-film','Glasgow Short Film Festival')}. Pick one session where you can learn about the work itself.</p></section>
<section class="calendar-brief"><h2>April to June: choose what you can actually afford</h2><p>Brighton and Edinburgh both have registration milestones before the festivals; see the <a href="${root}">dated calendar</a> rather than working backwards from opening night. Price the room, insurance, travel, accommodation, rehearsal and the ticket split before committing. Leave room in the budget for a poor sales week. If you’ve made your own short, ${dateLink('aesthetica-film-deadline','Aesthetica’s standard submission closes on 31st May')}; if you acted in one, let the rights-holder handle entries.</p><p>For screen actors, ${dateLink('flatpack','Flatpack in Birmingham')} and ${dateLink('raindance','Raindance in London')} offer different ways into independent film. Look for shorts programmes with discussions rather than assuming an industry pass is necessary.</p></section>
<section class="calendar-brief"><h2>July to September: make the trip count</h2><p>Totnes Fringe, ${dateLink('national-eisteddfod','the National Eisteddfod in Wales')} and Edinburgh give you three very different kinds of room. Choose on the basis of your work, not the event’s size. If you’re performing, bring a short description, a playable clip and a clear invitation to one show. If you’re attending, start by seeing the company’s work. Bristol’s ${dateLink('encounters','Encounters')} starts at the end of September for anyone concentrating on shorts.</p></section>
<section class="calendar-brief"><h2>October to December: follow the people you met</h2><p>${dateLink('aesthetica-festival','Aesthetica in York')} is the confirmed November screen date on this list. Monitor the organisers of ${link('https://www.bfi.org.uk/london-film-festival','BFI London Film Festival')}, ${link('https://belfastfilmfestival.org/','Belfast Film Festival')} and ${link('https://outburstarts.com/festival/','Outburst in Belfast')} for new dates and public industry sessions. We haven’t carried the previous edition’s dates forward. After any event, follow up with one specific point from a conversation or piece of work, not a mass email.</p></section>
<section class="calendar-brief"><h2>Smaller calls to keep an eye on</h2><p>${link('https://www.voilafestival.co.uk/','Voila! Theatre Festival')} gives March as its planned artist application opening; we haven’t found an exact day. Follow ${link('https://camdenfringe.com/','Camden Fringe')} for later programme dates, ${link('https://greatermanchesterfringe.co.uk/','Greater Manchester Fringe')} for its confirmed windows, and ${link('https://www.manipulatearts.co.uk/programme/manipulate-festival/','Manipulate Arts')} for visual theatre and puppetry. Treat dates on old callouts as old dates. When an application opens, check who can apply, what it pays or costs, who owns the finished material and whether you need to be available in person.</p><p><a href="${root}">See all confirmed dates and download the calendar</a></p></section>
</article>`;
put('year-ahead-2027.html',page(yearTitle,yearDesc,root+'year-ahead-2027.html',yearBody));
const extrasTitle='How to find paid film and TV extra work in the UK';
const extrasDesc='Where to look for verified UK supporting-artiste calls, how to register and what to check before accepting a booking.';
const extrasBody=hero(extrasTitle,extrasDesc)+`<article class="calendar-briefs">
<section class="calendar-brief"><h2>At a glance</h2><p>Supporting artistes help make a scene feel populated and believable. Some briefs ask for an activity or specialist skill; most are not speaking parts. Our dated entries show published shoot or fitting availability, not a closing date unless the organiser gives one. “Open” can change quickly.</p><figure class="calendar-illustration"><img src="/assets/calendar-extras.svg" alt="" width="1000" height="360" loading="lazy"><figcaption>Illustration: Acting UK</figcaption></figure></section>
<section class="calendar-brief"><h2>Why it might interest you</h2><p>It can bring in paid work, help you understand how a set works and fit around other jobs. It isn’t a substitute for pursuing character roles, and you shouldn’t expect to be allowed to use the footage in a reel. Judge the booking on its written terms, location and the actual time needed, not the production’s reputation.</p></section>
<section class="calendar-brief"><h2>How to apply</h2><p>${link('https://www.castingcollective.co.uk/artiste/casting-calls','Casting Collective’s paid casting calls')} lists work by location and brief. Its ${link('https://www.castingcollective.co.uk/artiste','supporting-artiste registration')} is free; check its ${link('https://www.castingcollective.co.uk/artiste/artiste-terms','current commission terms')} before taking a job. That is a rolling route, not a time-limited application.</p><p>${link('https://universalextras.co.uk/extras/how-it-works/','Uni-versal Extras registration')} explains profile activation and listing fees; it has a free option for eligible full-time students. Keep several recognisable recent photos and accurate measurements ready. A professional shoot isn’t a prerequisite simply to work as a film extra.</p><p>Before accepting, ask which agreement applies, the gross fee and deductions, and what’s paid for a fitting, travel, overtime or cancellation. Confirm when you are actually booked; being pencilled is not confirmation. Use the agency’s official portal for identity or right-to-work documents. Compare ${link('https://www.equity.org.uk/advice-and-support/rates-and-agreements','Equity’s rates and agreements')} and ${link('https://www.gov.uk/agency-workers-your-rights/entertainment-and-modelling-agencies','GOV.UK’s agency fee guidance')} if anything is unclear.</p><p><a href="${root}">Back to the calendar: choose Paid extras to see dated calls</a></p></section>
</article>`;
put('paid-film-extras.html',page(extrasTitle,extrasDesc,root+'paid-film-extras.html',extrasBody));
const esc=s=>s.replace(/\\/g,'\\\\').replace(/[\r\n]+/g,'\\n').replace(/[,;]/g,m=>'\\'+m);
const fold=s=>{let parts=[],p='',n=0;for(const c of s){const b=Buffer.byteLength(c);if(n+b>75){parts.push(p);p=' ';n=1;}p+=c;n+=b;}return [...parts,p].join('\r\n');};
const ymd=s=>s.replace(/-/g,'');
const utc=(day,time)=>{
 const instant=new Date(day+'T'+time+':00Z');
 const ukHour=Number(new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/London',hour:'2-digit',hourCycle:'h23'}).format(instant));
 const [localHour]=time.split(':').map(Number);
 const offset=(ukHour-localHour+24)%24;
 return new Date(+instant-offset*3600000).toISOString().replace(/[-:]/g,'').replace('.000','');
};
const events=rows.flatMap(r=>['BEGIN:VEVENT','UID:'+r.id+'@actinguk.com','DTSTAMP:'+ymd(r.revisionDate||input.checked)+'T000000Z',
 ...(r.sequence?['SEQUENCE:'+r.sequence]:[]),
 r.time?'DTSTART:'+utc(r.date,r.time):'DTSTART;VALUE=DATE:'+ymd(r.date),
 ...(!r.time?['DTEND;VALUE=DATE:'+ymd(plus(r.end||r.date,1))]:[]),
 'SUMMARY:'+esc(r.title),'DESCRIPTION:'+esc(r.summary+' '+r.whatToDo+' Official information: '+r.source),'URL:'+base+dayURL(r.date)+'#'+r.id,'END:VEVENT']);
put('calendar.ics',['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Acting UK//Actor Calendar//EN','CALSCALE:GREGORIAN','METHOD:PUBLISH',...events,'END:VCALENDAR'].map(fold).join('\r\n')+'\r\n');
const sitemap='sitemap.xml';
const old=fs.readFileSync(sitemap,'utf8').replace(/<url><loc>https:\/\/actinguk\.com\/guides\/actor-calendar\/[^<]*<\/loc><lastmod>[^<]*<\/lastmod><\/url>\n/g,'');
const URLs=[root,root+'spotlight.html',root+'year-ahead-2027.html',root+'paid-film-extras.html',...[...byDate.keys()].map(dayURL)];
fs.writeFileSync(sitemap,old.replace('</urlset>',URLs.map(u=>'<url><loc>'+base+u+'</loc><lastmod>'+input.checked+'</lastmod></url>\n').join('')+'</urlset>'));
console.log('Rendered '+rows.length+' entries across '+byDate.size+' dated briefings.');
