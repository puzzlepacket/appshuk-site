(()=>{'use strict';
const api='https://appshuk-analytics.puzzlepacket.workers.dev', by=id=>document.getElementById(id), sign=by('sign-in'), form=by('owner-login');let session='', gen=0, selection={days:'7'}, data=null, category='', app='', limitDays=30;
const fmt=n=>Number.isSafeInteger(n)&&n>=0?new Intl.NumberFormat('en-US').format(n):'—';
const countKeys=['engaged','visits','categoryViews','listingViews','clicks'];const normalized=s=>String(s).normalize('NFKD').replace(/\p{Diacritic}/gu,'').toLowerCase().trim();
const show=(id,v)=>{by(id).hidden=!v};const txt=(id,t)=>{by(id).textContent=t};const count=s=>s.every(Number.isSafeInteger)?s.reduce((a,b)=>a+b,0):null;
const sectionButtons=[...document.querySelectorAll('[data-period]')];
function setActive(id){for(const b of sectionButtons){const on=b.dataset.period===id;b.setAttribute('aria-pressed',on);b.classList.toggle('active',on);}}
function dailyOpen(on){show('daily',on);by('daily-toggle').setAttribute('aria-expanded',on);txt('daily-toggle',on?'Hide daily view':'View by day');}
function signedOut(note='',focus=true){clearMakerSubmission();clearListingSources();clearFeedback();session='';data=null;category='';app='';selection={days:'7'};limitDays=30;gen++;setActive('7');dailyOpen(false);show('dashboard',false);show('logout',false);show('gate',true);show('back-home',true);show('listing-focus',false);show('active-scope',false);for(const k of ['listing-rows','categories','sources','daily-rows'])by(k).replaceChildren();for(const k of [...countKeys,'range','focus-title','focus-dates','focus-views','focus-clicks','app-category-views','date-status','scope-title','scope-caption','listing-count'])txt(k,'');for(const k of ['listing-search','password'])by(k).value='';txt('login-status',note);if(focus)by('password').focus();}
function cell(row,text){const d=document.createElement('td');d.textContent=text;row.appendChild(d);return d;}
function linkButton(name,label,run){const a=document.createElement('button');a.type='button';a.className='row-link';a.textContent=name;a.setAttribute('aria-label',label);a.addEventListener('click',run);return a;}
function chosen(){const c=data?.categories?.find(x=>x.id===category),a=data?.rows?.find(x=>x.slug===app);const list=a?[a]:c?data.rows.filter(x=>x.categories.includes(c.id)):data?.rows||[];
 const cats=c?[c]:a?data.categories.filter(x=>x.parent&&a.categories.includes(x.id)):data?.categories||[];return {c,a,list,cats};}
function renderCounts(scope){const {c,a,list,cats}=scope;const name=a?.name||c?.name||'';show('active-scope',!!name);txt('scope-title',name);txt('scope-caption',a?'App selected. Category views are for the subcategories where it is listed.':c?'Category landing-page views, plus listing views and clicks for its current apps.':'');
 const engagementStart=data.engagementStart;
 txt('engaged',fmt(data.stats.engaged));
 txt('engagement-label',data.first===data.last?'Engaged browsers (estimate)':'Engaged browser-days (estimate)');
 txt('engagement-note',engagementStart?`One count per browser per Eastern day after a tap, click or keyboard action. Known bots and marked reviewers are excluded. Read-only visits can be missed; some agents can still count. Measurement started ${engagementStart}${data.last<engagementStart?' (after these dates)':''}.`:'The engagement estimate is not available yet.');
 txt('visits',fmt(data.stats.visits));txt('categoryViews',fmt(name?count(cats.map(x=>x.views)):data.stats.categoryViews));txt('listingViews',fmt(name?count(list.map(x=>x.views)):data.stats.listingViews));txt('clicks',fmt(name?count(list.map(x=>x.clicks)):data.stats.clicks));}
function renderCategories(){const table=by('categories');table.replaceChildren();const all=data?.categories||[];const showSubs=by('sub-toggle').checked;for(const top of all.filter(x=>!x.parent)){const rows=[top,...(showSubs?all.filter(x=>x.parent===top.id):[])];for(const r of rows){const tr=document.createElement('tr'),n=cell(tr,'');if(r.parent)n.className='level-2';const label=r.parent&&r.name===top.name?r.name+' (subcategory)':r.name;n.append(linkButton(label,`Show category ${label}`,()=>{category=r.id;app='';limitDays=30;renderScope();by('active-scope').scrollIntoView({block:'center'});}));cell(tr,fmt(r.views));table.append(tr);}}}
function renderApps(scope){const {c,a}=scope,t=by('listing-rows');t.replaceChildren();const q=normalized(by('listing-search').value);if(!data){txt('listing-count','');return;}const base=c?data.rows.filter(x=>x.categories.includes(c.id)):data.rows;const rows=base.filter(x=>!q||normalized(x.name).includes(q)||normalized(x.slug.replaceAll('-',' ')).includes(q));
 for(const {slug,name,views,clicks} of rows){if(!/^[a-z0-9-]+$/.test(slug))continue;const tr=document.createElement('tr'),td=cell(tr,'');td.append(linkButton(name,`Show stats for ${name}`,()=>{app=slug;limitDays=30;renderScope();by('focus-title').focus();}));cell(tr,fmt(views));cell(tr,fmt(clicks));t.append(tr);}
 txt('listing-count',rows.length?(q?`${rows.length} of ${base.length} listings`:`${rows.length} listings. Select a name to see its stats.`):'No listings match.');show('listing-focus',!!a);
 if(a){txt('focus-title',a.name);txt('focus-dates',`${data.first} to ${data.last} ET`);txt('focus-views',fmt(a.views));txt('focus-clicks',fmt(a.clicks));txt('focus-view-label',a.views===1?'listing view':'listing views');txt('focus-click-label',a.clicks===1?'click to maker':'clicks to maker');by('open-listing').href=`/apps/${a.slug}/`;const memberships=data.categories.filter(x=>x.parent&&a.categories.includes(x.id));txt('app-category-views',memberships.map(x=>`${x.name}: ${fmt(x.views)} category views`).join(' · '));}}
function sums(a,key){const out=new Map();for(const x of a)for(const [day,v] of (x[key]||[]))out.set(day,(out.get(day)||0)+v);return out;}
function renderDaily(scope){const t=by('daily-rows');t.replaceChildren();if(by('daily').hidden||!data)return;const {c,a,list,cats}=scope;const first=Date.parse(data.first+'T00:00:00Z'),last=Date.parse(data.last+'T00:00:00Z');const all=Math.round((last-first)/86400000)+1;
 txt('daily-scope',`${a?.name||c?.name||'All AppShuk'} · ${data.first} to ${data.last} ET. Page visits are always site-wide.`);const site=new Map(data.daily_site),ca=sums(cats,'daily'),ap=sums(list,'daily_views'),cl=!app&&!category&&data.daily_clicks?new Map(data.daily_clicks):sums(list,'daily_clicks');
 for(let i=0;i<Math.min(all,limitDays);i++){const day=new Date(last-i*86400000).toISOString().slice(0,10);const r=document.createElement('tr');cell(r,day);cell(r,fmt(data.stats.visits==null||!data.pathsComplete?null:site.get(day)||0));for(const m of [ca,ap,cl])cell(r,fmt(data.pathsComplete?m.get(day)||0:null));t.append(r);}show('more-days',limitDays<all);}
let sourceKey='', sourceController=null;
function clearListingSources(){if(sourceController)sourceController.abort();sourceController=null;sourceKey='';by('listing-sources-rows').replaceChildren();show('listing-sources-table',false);txt('listing-sources-state','');}
async function listingSources(a){
 if(!a||!data||!session){clearListingSources();return;}
 const {first,last}=data, key=`${first}:${last}:${a.slug}`;if(key===sourceKey)return;
 clearListingSources();sourceKey=key;
 if(a.views===0){txt('listing-sources-state','No source data for this listing in this date range.');return;}
 const controller=new AbortController();sourceController=controller;txt('listing-sources-state','Loading sources…');
 try{
  const p=new URLSearchParams({slug:a.slug,from:first,to:last,model:'2'});
  const r=await fetch(`${api}/v1/listing-sources?${p}`,{headers:{Authorization:`Bearer ${session}`},credentials:'omit',cache:'no-store',redirect:'error',signal:controller.signal});
  if(sourceController!==controller)return;if(r.status===401){signedOut('Your dashboard session expired. Sign in again.');return;}if(!r.ok)throw Error();
  const d=await r.json();if(sourceController!==controller)return;
  if(d.slug!==a.slug||d.first!==first||d.last!==last||!Array.isArray(d.sources))throw Error();
  const t=by('listing-sources-rows');for(const x of d.sources){if(!Array.isArray(x)||typeof x[0]!=='string'||!Number.isSafeInteger(x[1])||x[1]<=0)continue;const tr=document.createElement('tr');cell(tr,x[0]);cell(tr,fmt(x[1]));t.append(tr);}
  show('listing-sources-table',!!t.childElementCount);txt('listing-sources-state',t.childElementCount?'':'No source data for this listing in this date range.');
 }catch{if(sourceController===controller)txt('listing-sources-state','Traffic sources for this listing are temporarily unavailable.');}
}
function renderScope(){if(!data)return;const scope=chosen();renderCounts(scope);renderApps(scope);renderDaily(scope);listingSources(scope.a);}
function render(d){data=d;txt('range',`${d.first} to ${d.last} (Eastern time)`);by('date-from').value=d.first;by('date-to').value=d.last;
 const s=by('sources');s.replaceChildren();for(const [name,c] of d.sources){const tr=document.createElement('tr');cell(tr,name);cell(tr,fmt(c));s.append(tr);}if(d.sourcesUnavailable){const tr=document.createElement('tr');const td=cell(tr,'Traffic sources are temporarily unavailable.');td.colSpan=2;s.append(tr);}renderCategories();renderScope();
 const n=by('stats-status');n.classList.remove('waiting');n.hidden=!d.partial;n.textContent=d.partial?'Some stats are unavailable right now. A dash means unavailable, not zero.':'';}
async function load(){clearListingSources();const current=++gen;data=null;for(const id of ['listing-rows','categories','sources','daily-rows'])by(id).replaceChildren();show('listing-focus',false);txt('range','');txt('listing-count','');for(const k of countKeys)txt(k,'…');show('stats-status',true);by('stats-status').classList.add('waiting');txt('stats-status','Loading analytics…');
 try{const r=await fetch(`${api}/v1/analytics?${new URLSearchParams({...selection,model:'2'})}`,{headers:{Authorization:`Bearer ${session}`},credentials:'omit',cache:'no-store',redirect:'error'});if(current!==gen)return;if(r.status===401){signedOut('Your dashboard session expired. Sign in again.');return;}if(r.status===400){txt('date-status','Choose a date range up to two years, ending today or earlier.');throw Error('date');}if(!r.ok)throw Error();const d=await r.json();if(current===gen)render(d);}
 catch(e){if(current!==gen)return;for(const k of countKeys)txt(k,'—');by('stats-status').classList.remove('waiting');txt('stats-status',e.message==='date'?'Adjust the dates to load stats.':'Could not load stats. Choose a date range to try again.');}}
form.addEventListener('submit',async e=>{e.preventDefault();if(sign.disabled)return;sign.disabled=true;txt('login-status','Signing in…');
 try{const r=await fetch(`${api}/v1/session`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:by('username').value.trim(),password:by('password').value}),credentials:'omit',cache:'no-store',redirect:'error'});if(!r.ok){txt('login-status',r.status===401?'The username or password did not match.':r.status===429?'Too many tries. Wait a minute and try again.':'Sign-in is temporarily unavailable.');return;}
 const j=await r.json();if(typeof j.session!=='string'||!/^\d{10}\.[a-f0-9]{32}\.[a-f0-9]{64}$/.test(j.session))throw Error();session=j.session;txt('login-status','');show('gate',false);show('dashboard',true);show('logout',true);show('back-home',false);by('dashboard-title').focus();loadMakerSubmission();window.setTimeout(()=>{if(session)by('password').value='';},350);await Promise.allSettled([load(),loadFeedback()]);}
 catch{txt('login-status','Sign-in is temporarily unavailable.');}finally{sign.disabled=false;}});
for(const b of sectionButtons)b.addEventListener('click',()=>{const n=b.dataset.period;selection=/[my]$/.test(n)?{span:n}:{days:n};setActive(n);txt('date-status','');limitDays=30;load();});
by('dates').addEventListener('submit',e=>{e.preventDefault();const from=by('date-from').value,to=by('date-to').value,today=new Intl.DateTimeFormat('en-CA',{year:'numeric',month:'2-digit',day:'2-digit',timeZone:'America/New_York'}).format(new Date());if(!from||!to||to<from||to>today||Date.parse(to+'T00:00:00Z')-Date.parse(from+'T00:00:00Z')>731*86400000){txt('date-status','Choose a date range up to two years, ending today or earlier.');return;}txt('date-status','');selection={from,to};setActive('');limitDays=30;load();});
by('sub-toggle').addEventListener('change',renderCategories);by('listing-search').addEventListener('input',()=>renderApps(chosen()));by('clear-focus').addEventListener('click',()=>{app='';renderScope();by('listing-search').focus();});by('reset-scope').addEventListener('click',()=>{app='';category='';renderScope();});
by('daily-toggle').addEventListener('click',()=>{dailyOpen(by('daily').hidden);renderDaily(chosen());});by('more-days').addEventListener('click',()=>{limitDays+=30;renderDaily(chosen());});by('logout').addEventListener('click',()=>signedOut('Signed out.'));window.addEventListener('pagehide',()=>{if(session)signedOut('',false);});sign.disabled=false;

const feedbackLabels={new:'New',to_implement:'To implement',implemented:'Implemented',not_applicable:'Not applicable'};
const feedbackTime=new Intl.DateTimeFormat('en-US',{month:'short',day:'numeric',year:'numeric',hour:'numeric',minute:'2-digit',timeZone:'America/New_York',timeZoneName:'short'});
let inboxVersion=0,feedbackNext=null;
const feedbackEntry=new URLSearchParams(location.search).get('feedback-entry');
function clearFeedback(){inboxVersion++;feedbackNext=null;by('feedback-list').replaceChildren();by('feedback-more').hidden=true;by('feedback-more').disabled=false;by('feedback-refresh').disabled=false;txt('feedback-state','');}
function feedbackRequest(url,method='GET',body){return fetch(`${api}/v1/feedback-inbox${url}`,{method,headers:{Authorization:`Bearer ${session}`,...(body?{'Content-Type':'application/json'}:{})},...(body?{body:JSON.stringify(body)}:{}),credentials:'omit',cache:'no-store',redirect:'error'});}
function appendFeedback(item){
 if(!item||typeof item.id!=='string'||typeof item.message!=='string'||!Object.hasOwn(feedbackLabels,item.status)||!Number.isFinite(Date.parse(item.receivedAt)))return;
 const li=document.createElement('li'), body=document.createElement('div'), time=document.createElement('time'), message=document.createElement('p'), controls=document.createElement('div'), select=document.createElement('select'), save=document.createElement('button');
 li.className='feedback-item';time.dateTime=item.receivedAt;time.textContent=feedbackTime.format(new Date(item.receivedAt));message.className='feedback-message';message.textContent=item.message;body.append(time,message);controls.className='feedback-controls';
 select.setAttribute('aria-label','Status for feedback received '+time.textContent);for(const [key,label] of Object.entries(feedbackLabels)){const o=document.createElement('option');o.value=key;o.textContent=label;select.append(o);}select.value=item.status;
 save.className='pill';save.type='button';save.textContent='Save';save.disabled=true;select.addEventListener('change',()=>{save.disabled=select.value===item.status;});
 save.addEventListener('click',async()=>{const run=inboxVersion,wanted=select.value;save.disabled=true;select.disabled=true;txt('feedback-state','Saving status…');
  try{const r=await feedbackRequest('','POST',{id:item.id,status:wanted});if(run!==inboxVersion)return;if(r.status===401){signedOut('Your dashboard session expired. Sign in again.');return;}if(!r.ok)throw Error('feedback status');item.status=(await r.json()).status;if(run!==inboxVersion)return;select.value=item.status;txt('feedback-state','Status saved.');}
  catch{if(run===inboxVersion)txt('feedback-state','Could not save this status. Try again.');}finally{if(run===inboxVersion){select.disabled=false;save.disabled=select.value===item.status;}}
 });
 const del=document.createElement('button'), confirm=document.createElement('div'), warning=document.createElement('p'), yes=document.createElement('button'), cancel=document.createElement('button');
 del.type=yes.type=cancel.type='button';del.className='pill feedback-delete';yes.className='pill feedback-delete-confirm';cancel.className='pill';confirm.className='feedback-delete-box';confirm.hidden=true;
 del.textContent='Delete';del.setAttribute('aria-label','Delete feedback received '+time.textContent);del.setAttribute('aria-expanded','false');confirm.id='feedback-remove-'+item.id;del.setAttribute('aria-controls',confirm.id);
 warning.textContent='Delete this message permanently? It can’t be recovered.';yes.textContent='Delete permanently';cancel.textContent='Cancel';
 const showConfirm=on=>{confirm.hidden=!on;del.setAttribute('aria-expanded',String(on));(on?cancel:del).focus();};
 del.onclick=()=>showConfirm(confirm.hidden);cancel.onclick=()=>showConfirm(false);confirm.onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();showConfirm(false);}};
 yes.onclick=async()=>{const run=inboxVersion;yes.disabled=true;cancel.disabled=true;del.disabled=true;save.disabled=true;select.disabled=true;txt('feedback-state','Deleting feedback…');
  try{const r=await feedbackRequest('','DELETE',{id:item.id});if(run!==inboxVersion)return;if(r.status===401){signedOut('Your dashboard session expired. Sign in again.');return;}if(!r.ok&&r.status!==404)throw Error('feedback delete');
   const focus=li.nextElementSibling?.querySelector('.feedback-delete')||li.previousElementSibling?.querySelector('.feedback-delete')||by('feedback-title');li.remove();focus.focus({preventScroll:true});txt('feedback-state',by('feedback-list').children.length?'Feedback deleted.':'Feedback deleted. No other messages are shown.');
  }catch{if(run===inboxVersion)txt('feedback-state','Could not delete this feedback. Try again.');}finally{if(run===inboxVersion){yes.disabled=false;cancel.disabled=false;del.disabled=false;save.disabled=select.value===item.status;select.disabled=false;}}
 };
 confirm.append(warning,yes,cancel);controls.append(select,save,del);li.append(body,controls,confirm);by('feedback-list').append(li);
}
async function loadFeedback(more=false){if(!session)return;if(!more)clearFeedback();const run=++inboxVersion, next=feedbackNext;
 if(more&&!next)return;by('feedback-more').disabled=true;by('feedback-refresh').disabled=true;txt('feedback-state','Loading feedback…');
 try{const r=await feedbackRequest(more?'?'+new URLSearchParams(next):feedbackEntry?'?'+new URLSearchParams({entry:feedbackEntry}):'');if(run!==inboxVersion)return;if(r.status===401){signedOut('Your dashboard session expired. Sign in again.');return;}if(!r.ok)throw Error('feedback');const data=await r.json();if(run!==inboxVersion)return;for(const item of data.items)appendFeedback(item);feedbackNext=data.next;by('feedback-more').hidden=!feedbackNext;txt('feedback-state',by('feedback-list').children.length?'':'No feedback yet.');}
 catch{if(run===inboxVersion)txt('feedback-state','Could not load feedback. Try again.');}finally{if(run===inboxVersion){by('feedback-more').disabled=false;by('feedback-refresh').disabled=false;}}
}
by('feedback-refresh').addEventListener('click',()=>loadFeedback());by('feedback-more').addEventListener('click',()=>loadFeedback(true));
by('feedback-jump').addEventListener('click',()=>by('feedback-title').focus({preventScroll:true}));

const makerEntry=new URLSearchParams(location.search).get('submission');
let makerReviewRequest=0,makerIconUrl="",makerShotUrls=[];
function clearMakerSubmission(){makerReviewRequest++;if(makerIconUrl){URL.revokeObjectURL(makerIconUrl);makerIconUrl="";}makerShotUrls.forEach(u=>URL.revokeObjectURL(u));makerShotUrls=[];show('maker-submission',false);by('maker-submission-details').replaceChildren();txt('maker-submission-state','');}
async function loadMakerSubmission(){
 if(!session||!makerEntry||!/^([0-9a-f]{8}-)([0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(makerEntry))return;
 clearMakerSubmission();const serial=makerReviewRequest;show('maker-submission',true);txt('maker-submission-state','Loading submission…');
 try{
  const params=new URLSearchParams({entry:makerEntry});
  const r=await fetch(`${api}/v1/maker-submission?${params}`,{headers:{Authorization:`Bearer ${session}`},credentials:'omit',cache:'no-store',redirect:'error',signal:AbortSignal.timeout(12000)});
  if(serial!==makerReviewRequest||!session)return;
  if(r.status===401){signedOut('Your dashboard session expired. Sign in again.');return;}
  if(r.status===404){txt('maker-submission-state','This submission could not be found.');return;}
  if(!r.ok)throw Error();const row=await r.json();if(serial!==makerReviewRequest||!session||row.id!==makerEntry)return;
  const dl=by('maker-submission-details');
  function fact(label,value){if(typeof value!=='string'||!value)return;const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=label;dd.textContent=value;dl.append(dt,dd);}
  fact('App',row.app);fact('Maker',row.maker);fact('Reference',row.reference);
  if(row.companion&&/^([0-9a-f]{8}-)([0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(row.companion.primaryId)&&typeof row.companion.primaryReference==='string'){
   fact('Listing review','Companion view of the same product. Do not list separately. Primary submission: ');const note=dl.lastElementChild,a=document.createElement('a');const u=new URL(location.pathname,location.origin);u.searchParams.set('submission',row.companion.primaryId);u.hash='maker-submission';a.href=u.href;a.textContent=row.companion.primaryReference;note.append(' ',a);
  }
  if(Number.isFinite(Date.parse(row.receivedAt)))fact('Received',new Intl.DateTimeFormat('en-US',{dateStyle:'medium',timeStyle:'short',timeZone:'America/New_York'}).format(new Date(row.receivedAt))+' ET');
  const statuses={pending_review:'Pending review',reviewed:'Reviewed',withheld:'Withheld'};fact('Review status',statuses[row.status]);fact('Category',row.category);fact('Submitted pricing',row.pricing);fact('Description',row.description);
  try{const u=new URL(row.link);if(['http:','https:'].includes(u.protocol)&&!u.username&&!u.password){fact('App link',u.href);const dd=dl.lastElementChild,a=document.createElement('a');a.href=u.href;a.textContent=u.href;a.target='_blank';a.rel='noopener noreferrer';dd.replaceChildren(a);}}catch{}
  if(Number.isSafeInteger(row.photoCount)&&row.photoCount>=0){
   if(row.photoCount===0)fact('Screenshots','None stored');
   else{fact('Screenshots','Loading private screenshots…');const dd=dl.lastElementChild;loadMakerShots(params,serial,dd,Math.min(row.photoCount,3));}
  }
  if(row.hasIcon===true){
   fact('App icon','Loading private icon…');const dd=dl.lastElementChild;
   loadMakerIcon(params,serial,dd);
  }else fact('App icon','None uploaded');
  txt('maker-submission-state','');by('maker-submission-heading').focus();
 }catch{if(serial===makerReviewRequest)txt('maker-submission-state','Could not load this submission. Try opening the link again.');}
}
async function loadMakerShots(params,serial,dd,count){
 const list=document.createElement('div');list.className='maker-review-shots';const slots=[];
 for(let n=1;n<=count;n++){const slot=document.createElement('div');slot.textContent=`Loading screenshot ${n}…`;list.append(slot);slots.push(slot);}
 dd.replaceChildren(list);
 await Promise.all(slots.map(async(slot,i)=>{const n=i+1;
  try{
   const q=new URLSearchParams(params);q.set('n',String(n));
   const r=await fetch(`${api}/v1/maker-submission-screenshot?${q}`,{headers:{Authorization:`Bearer ${session}`},credentials:'omit',cache:'no-store',redirect:'error',signal:AbortSignal.timeout(20000)});
   if(serial!==makerReviewRequest||!session)return;
   if(r.status===401){signedOut('Your dashboard session expired. Sign in again.');return;}
   if(!r.ok||r.headers.get('Content-Type')!=='image/jpeg')throw Error();
   const blob=await r.blob();if(serial!==makerReviewRequest||!session)return;
   const url=URL.createObjectURL(blob);makerShotUrls.push(url);const img=new Image();img.src=url;img.alt=`Screenshot ${n} submitted by the maker`;
   img.addEventListener('error',()=>{if(serial===makerReviewRequest)slot.textContent=`Screenshot ${n} could not be displayed.`;});
   const b=document.createElement('button');b.type='button';b.className='maker-review-shot';b.setAttribute('aria-pressed','false');b.title='Enlarge or shrink';
   b.addEventListener('click',()=>b.setAttribute('aria-pressed',String(slot.classList.toggle('large'))));b.append(img);slot.replaceChildren(b);
  }catch{if(serial===makerReviewRequest)slot.textContent=`Screenshot ${n} could not be loaded.`;}
 }));
}
async function loadMakerIcon(params,serial,dd){
 try{
  const r=await fetch(`${api}/v1/maker-submission-icon?${params}`,{headers:{Authorization:`Bearer ${session}`},credentials:'omit',cache:'no-store',redirect:'error',signal:AbortSignal.timeout(12000)});
  if(serial!==makerReviewRequest||!session)return;
  if(r.status===401){signedOut('Your dashboard session expired. Sign in again.');return;}
  if(!r.ok||r.headers.get('Content-Type')!=='image/png')throw Error();
  const blob=await r.blob();if(serial!==makerReviewRequest||!session)return;if(blob.size>655360)throw Error();
  makerIconUrl=URL.createObjectURL(blob);const img=new Image();img.src=makerIconUrl;img.alt='App icon submitted by the maker';img.className='maker-review-icon';img.addEventListener('error',()=>{if(serial===makerReviewRequest)dd.textContent='The app icon could not be displayed.';});dd.replaceChildren(img);
 }catch{if(serial===makerReviewRequest)dd.textContent='The app icon could not be loaded.';}
}
})();
