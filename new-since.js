(()=>{'use strict';
 const key='appshuk-new-since-v1', gap=30*60_000, safe=/^[a-z0-9][a-z0-9-]{0,95}$/;
 const known=a=>Array.isArray(a)?a.filter(x=>typeof x==='string'&&safe.test(x)).slice(0,5000):null;
 const state=()=>{try{return JSON.parse(localStorage.getItem(key));}catch{return null;}};
 const month=new Intl.DateTimeFormat('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'});
 const byNewest=(a,b)=>b.dt.localeCompare(a.dt)||a.t.localeCompare(b.t,'en')||a.s.localeCompare(b.s,'en');
 const slugOf=a=>/^\/apps\/([^/]+)\/$/.exec(a?.pathname||'')?.[1];
 const element=(tag,text='',cls='')=>{const node=document.createElement(tag);if(text)node.textContent=text;if(cls)node.className=cls;return node;};
 function build(a,home,section){
   const link=element('a'), img=element('img'), copy=element(home?'div':'span','',home?'new-card-copy':'');
   link.href='/apps/'+a.s+'/';if(home)link.className='app';
   img.alt='';img.loading='lazy';img.width=img.height=home?56:46;
   if(/^img\/apps\/[a-z0-9][a-z0-9._-]*$/i.test(a.img))img.src='/'+a.img;
   copy.append(element('strong',a.t));
   if(home){copy.append(element('span',a.d,'new-summary'),element('span',section,'new-category'));const arrow=element('i','›');arrow.setAttribute('aria-hidden','true');link.append(img,copy,arrow);return link;}
   copy.append(element('small',section),element('span',a.d,'new-summary-text'));
   link.append(img,copy);const item=element('li');item.append(link);return item;
 }
 function syncNewViews(catalog, ordered, feed){
   const rail=document.querySelector('#new')?.closest('.shelf')?.querySelector('.rail');
   const subToDoor=new Map((catalog.subs||[]).map(s=>[s.s,s.d])), sectionName=new Map((catalog.doors||[]).map(d=>[d.s,d.n]));
   for(const [container,home] of [[rail,true],[feed,false]])if(container){
     const existing=new Map(Array.from(container.children).map(n=>[slugOf(home?n:n.querySelector('a')),n]));
     const rows=(home?ordered.slice(0,9):ordered).map(a=>{
       const item=existing.get(a.s)||build(a,home,sectionName.get(subToDoor.get(a.c?.[0]))||'');
       let date=item.querySelector('time');if(!date){date=element('time');(home?item.querySelector('.new-card-copy'):item.querySelector('a')).append(date);}
       date.dateTime=a.dt;date.textContent=month.format(new Date(a.dt+'T12:00:00Z'));return item;
     });
     // Leave the existing nodes in place when the static page already matches.
     if(rows.length!==container.children.length||rows.some((n,i)=>n!==container.children[i]))container.replaceChildren(...rows);
   }
 }
 const meta=document.querySelector('meta[name="appshuk-build"]')?.content;
 fetch('/search-index.json'+(meta?'?v='+encodeURIComponent(meta):'')).then(r=>{if(!r.ok)throw Error('index');return r.json();}).then(catalog=>{
  const latest=[...new Set((catalog.apps||[]).map(x=>x.s).filter(x=>typeof x==='string'&&safe.test(x)))];if(!latest.length)return;
  const feed=document.querySelector('.new-feed');
  const ordered=(catalog.apps||[]).filter(a=>typeof a.s==='string'&&safe.test(a.s)&&typeof a.t==='string'&&typeof a.dt==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(a.dt)&&Number.isFinite(Date.parse(a.dt))).sort(byNewest);
  if(ordered.length===latest.length)syncNewViews(catalog,ordered,feed);

  const old=state(), now=Date.now(), active=old?.last>0&&old.last<=now&&now-old.last<gap;
  const prior=active?known(old?.prior):known(old?.current);
  try{localStorage.setItem(key,JSON.stringify({last:now,prior,current:latest}));}catch{}
  const priorSet=new Set(prior||[]), changed=new Set(prior?latest.filter(s=>!priorSet.has(s)):[]);
  document.querySelectorAll('[data-new-since]').forEach(a=>{if(changed.size){a.textContent=changed.size+' new since your last visit';a.hidden=false;}});
  if(new URLSearchParams(location.search).get('since')!=='1')return;
  const status=document.querySelector('[data-ms-since-status]');if(!feed||!status)return;
  const same=feed.parentElement.querySelector('[data-new-since]'), all=feed.parentElement.querySelector('[data-ms-show-all]');if(same)same.hidden=true;if(all)all.hidden=false;
  if(!prior){status.textContent='There’s no earlier visit saved in this browser. Showing all new apps.';status.hidden=false;return;}
  for(const row of feed.children)row.hidden=!changed.has(slugOf(row.querySelector('a')));
  const countText=changed.size?changed.size+(changed.size===1?' listing added':' listings added')+' since your last visit.':'There are no new apps since your last visit.';
  status.textContent=countText;status.hidden=false;document.querySelector('.new-results').hidden=true;
 }).catch(()=>{});
})();
