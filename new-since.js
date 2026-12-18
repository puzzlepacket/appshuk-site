(()=>{'use strict';
 const key='appshuk-new-since-v1', gap=30*60_000, safe=/^[a-z0-9][a-z0-9-]{0,95}$/;
 const known=a=>Array.isArray(a)?a.filter(x=>typeof x==='string'&&safe.test(x)).slice(0,5000):null;
 const state=()=>{try{return JSON.parse(localStorage.getItem(key));}catch{return null;}};
 const meta=document.querySelector('meta[name="appshuk-build"]')?.content;
 fetch('/search-index.json'+(meta?'?v='+encodeURIComponent(meta):'')).then(r=>{if(!r.ok)throw Error('index');return r.json();}).then(catalog=>{
  const latest=[...new Set((catalog.apps||[]).map(x=>x.s).filter(x=>typeof x==='string'&&safe.test(x)))];if(!latest.length)return;
  const old=state(), now=Date.now(), active=old?.last>0&&old.last<=now&&now-old.last<gap;
  const prior=active?known(old?.prior):known(old?.current);
  try{localStorage.setItem(key,JSON.stringify({last:now,prior,current:latest}));}catch{}
  const priorSet=new Set(prior||[]), changed=new Set(prior?latest.filter(s=>!priorSet.has(s)):[]);
  document.querySelectorAll('[data-new-since]').forEach(a=>{if(changed.size){a.textContent=changed.size+' new since your last visit';a.hidden=false;}});
  if(new URLSearchParams(location.search).get('since')!=='1')return;
  const feed=document.querySelector('.new-feed'), status=document.querySelector('[data-ms-since-status]');if(!feed||!status)return;
  const same=feed.parentElement.querySelector('[data-new-since]'), all=feed.parentElement.querySelector('[data-ms-show-all]');if(same)same.hidden=true;if(all)all.hidden=false;
  if(!prior){status.textContent='There’s no earlier visit saved in this browser. Showing all new apps.';status.hidden=false;return;}
  const shown=new Set();for(const row of feed.children){const s=/^\/apps\/([^/]+)\/$/.exec(row.querySelector('a')?.pathname||'')?.[1];row.hidden=!changed.has(s);if(!row.hidden)shown.add(s);}
  const map=new Map(catalog.apps.map(a=>[a.s,a]));for(const s of changed)if(!shown.has(s)){
    const a=map.get(s), row=document.createElement('li'), link=document.createElement('a'), text=document.createElement('span'),title=document.createElement('strong'),desc=document.createElement('span');link.href='/apps/'+s+'/';title.textContent=a.t;desc.className='new-summary-text';desc.textContent=a.d; text.append(title,desc);link.append(text);row.append(link);feed.prepend(row);
  }
  const countText=changed.size?changed.size+(changed.size===1?' listing added':' listings added')+' since your last visit.':'There are no new apps since your last visit.';
  status.textContent=countText;status.hidden=false;document.querySelector('.new-results').hidden=true;
 }).catch(()=>{});
})();
