(()=>{'use strict';
 const key='appshuk-my-shuk-v1',slug=/^[a-z0-9][a-z0-9-]{0,95}$/;
 const safe=a=>Array.isArray(a)?[...new Set(a.filter(x=>typeof x==='string'&&slug.test(x)))].slice(0,250):[];
 let saved=[],catalog=null;const page=document.querySelector('.ms-page');
 const list=page?.querySelector('[data-ms-list]'), empty=page?.querySelector('[data-ms-empty]'), status=page?.querySelector('[data-ms-list-status]');
 function read(){try{return safe(JSON.parse(localStorage.getItem(key)));}catch{return saved;}}
 function storageMessage(text,announce=false){if(status)status.textContent=text;const target=document.querySelector('[data-ms-action-status]');if(target){target.textContent=text;target.classList.toggle('myshuk-error',announce);}}
 function press(s){saved=read();const keep=!saved.includes(s),next=safe(keep?[...saved,s]:saved.filter(x=>x!==s));
  if(keep&&!next.includes(s)){storageMessage('My Shuk is full. Remove a saved app before adding another.',true);return;}
  try{localStorage.setItem(key,JSON.stringify(next));saved=next;storageMessage(keep?'Saved to My Shuk.':'Removed from My Shuk.');}catch{storageMessage('This browser won’t save site data. Nothing was changed.',true);}
  draw();
 }
 function draw(){
  document.querySelectorAll('[data-ms-save]').forEach(b=>{const on=saved.includes(b.dataset.msSave);b.setAttribute('aria-pressed',String(on));b.textContent=on?'✓ Saved to My Shuk':'Save to My Shuk';b.hidden=false;const link=b.parentElement.querySelector('[data-ms-open]');if(link)link.hidden=!on;});
  if(!list||!empty)return;
  empty.hidden=!!saved.length;list.replaceChildren();
  for(const s of saved){const a=catalog?.get(s),li=document.createElement('li'),link=document.createElement('a'),remove=document.createElement('button');
   link.className='ms-card-link';link.href='/apps/'+s+'/';
   if(a?.img&&/^img\/apps\/[a-zA-Z0-9._-]+$/.test(a.img)){const icon=document.createElement('img');icon.src='/'+a.img;icon.alt='';icon.width=42;icon.height=42;link.append(icon);}
   link.append(document.createTextNode(a?.t||s.split('-').map(x=>x.charAt(0).toUpperCase()+x.slice(1)).join(' ')));
   remove.type='button';remove.className='ms-remove';remove.textContent='Remove';remove.setAttribute('aria-label','Remove '+link.textContent+' from My Shuk');
   remove.onclick=()=>{const index=[...list.children].indexOf(li);press(s);(list.children[index]?.querySelector('button')||list.lastElementChild?.querySelector('button')||page.querySelector('[data-ms-browse]'))?.focus();};li.append(link,remove);list.append(li);
  }
 }
 window.addEventListener('storage',e=>{if(e.key===key||e.key===null){saved=read();draw();}});
 window.addEventListener('pageshow',e=>{if(e.persisted){saved=read();draw();}});
 document.querySelectorAll('[data-ms-save]').forEach(b=>b.addEventListener('click',()=>{if(slug.test(b.dataset.msSave))press(b.dataset.msSave);}));
 if(page)fetch('/search-index.json').then(r=>r.ok?r.json():null).then(j=>{if(!Array.isArray(j?.apps))return;catalog=new Map(j.apps.map(a=>[a.s,a]));draw();}).catch(()=>{});
 saved=read();draw();
})();
