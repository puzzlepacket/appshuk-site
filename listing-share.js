(()=>{'use strict';
const card=document.querySelector('[data-app-share]');if(!card)return;
const url=card.dataset.shareUrl,title=card.dataset.shareTitle;
if(!/^https:\/\/theappshuk\.com\/apps\/[a-z0-9-]+\/$/.test(url))return;
const button=card.querySelector('button'), status=card.querySelector('[role=status]'), field=card.querySelector('input');
button.hidden=false;
button.addEventListener('click',async()=>{status.textContent='';
 if(navigator.share){try{await navigator.share({title:`${title} on AppShuk`,url});return;}catch(e){if(e?.name==='AbortError')return;}}
 try{await navigator.clipboard.writeText(url);status.textContent='Link copied.';field.hidden=true;}
 catch{field.hidden=false;field.focus();field.select();status.textContent='Copy the selected link.';}
});
})();
