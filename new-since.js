(()=>{'use strict';
 const key='appshuk-new-since-v1', gap=30*60_000, safe=/^[a-z0-9][a-z0-9-]{0,95}$/;
 const known=a=>Array.isArray(a)?a.filter(x=>typeof x==='string'&&safe.test(x)).slice(0,5000):null;
 const state=()=>{try{return JSON.parse(localStorage.getItem(key));}catch{return null;}};
 const slugOf=a=>/^\/apps\/([^/]+)\/$/.exec(a?.pathname||'')?.[1];
 const meta=document.querySelector('meta[name="appshuk-build"]')?.content;
 fetch('/search-index.json'+(meta?'?v='+encodeURIComponent(meta):'')).then(r=>{if(!r.ok)throw Error('index');return r.json();}).then(catalog=>{
  const latest=[...new Set((catalog.apps||[]).map(x=>x.s).filter(x=>typeof x==='string'&&safe.test(x)))];if(!latest.length)return;
  const feed=document.querySelector('.new-feed');
  // The window runs from when a visit starts. Later page loads must not extend it, or regular visitors never reset.
  const old=state(), now=Date.now(), active=old?.start>0&&old.start<=now&&now-old.start<gap;
  const prior=active?known(old?.prior):known(old?.current);
  // Opening the New page means the new listings were seen, so they stop being marked from the next page on.
  const seen=location.pathname.startsWith('/new/');
  try{localStorage.setItem(key,JSON.stringify({start:active?old.start:now,prior:seen?latest:prior,current:latest}));}catch{}
  const priorSet=new Set(prior||[]), changed=new Set(prior?latest.filter(s=>!priorSet.has(s)):[]);
  document.querySelectorAll('[data-new-since]').forEach(a=>{if(changed.size){a.textContent=changed.size+' new since your last visit';a.hidden=false;}});
  document.querySelectorAll('[data-app-slug]').forEach(row=>{
    const marker=row.querySelector('.v2-new-listing');
    if(!marker||!changed.has(row.dataset.appSlug))return;
    marker.hidden=false;
    row.setAttribute('aria-description',marker.textContent.trim());
  });
  if(new URLSearchParams(location.search).get('since')!=='1')return;
  const status=document.querySelector('[data-ms-since-status]');if(!feed||!status)return;
  const same=feed.parentElement.querySelector('[data-new-since]'), all=feed.parentElement.querySelector('[data-ms-show-all]');if(same)same.hidden=true;if(all)all.hidden=false;
  if(!prior){status.textContent='There’s no earlier visit saved in this browser. Showing all new apps.';status.hidden=false;return;}
  for(const row of feed.children)row.hidden=!changed.has(slugOf(row.querySelector('a')));
  const countText=changed.size?changed.size+(changed.size===1?' listing added':' listings added')+' since your last visit.':'There are no new apps since your last visit.';
  status.textContent=countText;status.hidden=false;document.querySelector('.new-results').hidden=true;
 }).catch(()=>{});
})();
