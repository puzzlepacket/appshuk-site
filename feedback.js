(()=>{'use strict';
 const script=document.currentScript;
 document.addEventListener('click',e=>{if(!e.target.closest?.('[data-open-feedback]'))return;const d=document.querySelector('.v2-settings-feedback');if(d){d.open=true;setTimeout(()=>d.scrollIntoView({block:'nearest'}),0);}});
 let pending;
 function setup(box){
 const form=box.querySelector('form'),input=form.elements.message,note=box.querySelector('.feedback-result'),status=box.querySelector('.feedback-status'),button=form.querySelector('button'),place=form.querySelector('.feedback-challenge');
 const key=script?.dataset.sitekey,endpoint=script?.dataset.endpoint;
 let nonce,previous;
 if(!key||!endpoint)return;
 function load(){if(window.turnstile?.render)return Promise.resolve(window.turnstile);if(pending)return pending;
   pending=new Promise((resolve,reject)=>{const n=document.createElement('script');const clean=()=>{clearTimeout(timer);delete window.appshukFeedbackTurnstileReady;};
     const timer=setTimeout(()=>{clean();n.remove();reject(Error('timeout'));},12000);
     window.appshukFeedbackTurnstileReady=()=>{clean();resolve(window.turnstile);};
     n.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=appshukFeedbackTurnstileReady';n.async=true;
     n.onerror=()=>{clean();n.remove();reject(Error('unavailable'));};document.head.append(n);
   }).catch(e=>{pending=null;throw e;});return pending;
 }
 async function check(){const w=await load();if(!w?.render)throw Error('unavailable');return new Promise((resolve,reject)=>{let id,done=false;const timeout=setTimeout(()=>finish(),68000);
   function finish(token){if(done)return;done=true;clearTimeout(timeout);if(id!==undefined)try{w.remove(id)}catch{};if(token)resolve(token);else reject(Error('spam check'));}
   try{id=w.render(place,{sitekey:key,action:'appshuk_feedback',execution:'execute',appearance:'interaction-only','response-field':false,callback:finish,'expired-callback':()=>finish(),'error-callback':()=>finish()});w.execute(id);}catch{finish();}
 });}
 function fail(txt){status.textContent=txt;}
 form.addEventListener('submit',async event=>{
   event.preventDefault();if(button.disabled)return;
   const message=input.value.trim();if(!message||message.length>1500){fail('Enter your idea or feedback (up to 1,500 characters).');input.focus();return;}
   if(message!==previous){nonce=crypto.randomUUID();previous=message;}
   button.disabled=true;input.readOnly=true;fail('Sending…');
   try { const token=await check();const r=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:nonce,message,token}),credentials:'omit',cache:'no-store',redirect:'error',signal:AbortSignal.timeout(11000)});
      if(r.status===202){form.reset();form.hidden=true;note.hidden=false;note.focus();return;}
      fail(r.status===429?'Too many tries. Wait a minute and try again.':'Couldn’t send your feedback. Your message is still here. Try again.');
   }catch{fail('Couldn’t finish the spam check or send your feedback. Your message is still here. Try again.');}
   finally{input.readOnly=false;button.disabled=false;}
 });
 button.disabled=false;
 }
 document.querySelectorAll('#feedback,[data-feedback]').forEach(setup);
})();
