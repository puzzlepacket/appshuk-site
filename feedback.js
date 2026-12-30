(()=>{'use strict';
 // Fallback for filtered connections and blockers, shared with the signup box (updates.js).
 const HELP_TO='info@theappshuk.com', counted=new Set();let styled=false;
 function el(tag,text,cls){const n=document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n;}
 function style(){if(styled)return;styled=true;document.head.append(el('style','.check-help.check-help{grid-column:1/-1;flex-basis:100%;width:100%;box-sizing:border-box;border:2px solid #d9a21b;border-radius:14px;padding:14px 16px;margin:12px 0 0;background:#fff8e6;color:#1b1f3b;text-align:left;overflow-wrap:anywhere}.check-help.check-help[hidden]{display:none}.check-help.check-help p{margin:0 0 10px;color:#1b1f3b;font-size:15px;line-height:1.4}.check-help.check-help{container-type:inline-size}.check-help .check-help-actions{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;margin:0 0 10px}@container (min-width:480px){.check-help .check-help-actions{grid-template-columns:repeat(3,minmax(0,1fr))}}.check-help.check-help .check-help-actions>*{font:inherit;font-size:15px;font-weight:700;width:100%;line-height:1.2;text-align:center;min-height:44px;margin:0;padding:8px 16px;box-sizing:border-box;border-radius:999px;border:2px solid #1b1f3b;background:#fff;color:#1b1f3b;text-decoration:none;display:inline-flex;align-items:center;justify-content:center;cursor:pointer}.check-help.check-help .check-help-actions>a{background:#1b1f3b;color:#fff}.check-help.check-help textarea{display:block;width:100%;min-height:120px;box-sizing:border-box;font:inherit;background:#fff;color:#1b1f3b}.check-help.check-help textarea[hidden]{display:none}'));}
 function count(path,title,tries=0){if(counted.has(path))return;try{const gc=window.goatcounter;if(!gc?.url){if(tries<5)setTimeout(()=>count(path,title,tries+1),2000);return;}counted.add(path);if(gc.filter?.())return;const raw=gc.url({path,title,referrer:'',event:true});if(!raw)return;const hit=new URL(raw);if(hit.origin!=='https://theappshuk.goatcounter.com')return;hit.searchParams.delete('q');if(!navigator.sendBeacon?.(hit.href))new Image().src=hit.href;}catch{/* Counting must never get in the way of the form. */}}
 window.appshukCheckHelp=(form,{kind,subject,body,retry,filled='answers',extra=''})=>{
   style();
   const box=el('div','','check-help'),text=el('p'),actions=el('div','','check-help-actions'),again=el('button','Try again'),mail=el('a','Email it instead'),copy=el('button','Copy my '+filled),note=el('p'),manual=el('textarea');
   box.hidden=true;box.setAttribute('role','alert');again.type=copy.type='button';mail.href='mailto:'+HELP_TO;manual.readOnly=true;manual.hidden=true;manual.setAttribute('aria-label','Text to copy');
   actions.append(again,mail,copy);box.append(text,actions,note,manual);form.after(box);
   const NOTE=`Or write to ${HELP_TO}.${extra?' '+extra:''}`;
   const copyText=async t=>{try{await navigator.clipboard.writeText(t);return true;}catch{return false;}};
   const showManual=t=>{manual.value=t;manual.hidden=false;manual.focus();manual.select();};
   const href=t=>`mailto:${HELP_TO}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(t.replace(/\n/g,'\r\n'))}`;
   mail.addEventListener('click',()=>{const t=body();let url=href(t);if(url.length>1900){url=href('Paste your text here.');copyText(t).then(ok=>{if(ok)note.textContent='It is too long to fill in automatically, so it is copied. Paste it into the email. '+NOTE;else{showManual(t);note.textContent='Copy the text below into your email. '+NOTE;}});}mail.href=url;});
   copy.addEventListener('click',async()=>{const t=body();if(await copyText(t)){manual.hidden=true;note.textContent='Copied. '+NOTE;}else{showManual(t);note.textContent='Select and copy the text below. '+NOTE;}});
   again.addEventListener('click',()=>{box.hidden=true;retry();});
   return {show(reason){text.textContent=(reason==='send'?'This couldn’t connect.':'The spam check didn’t load.')+' A filter or ad blocker may be blocking it. What you typed is still here.';note.textContent=NOTE;manual.hidden=true;box.hidden=false;count(`metric/${kind}-check-failed/${reason}`,`${kind} check failed: ${reason}`);},hide(){box.hidden=true;}};
 };
})();
(()=>{'use strict';
 const script=document.currentScript;
 // Feedback and Report open the settings dialog showing only the form. A report starts with the listing's name.
 let prefill='';
 document.addEventListener('click',e=>{
   const trigger=e.target.closest?.('[data-open-settings],[data-open-feedback]'),dialog=document.getElementById('v2-settings');if(!trigger||!dialog)return;
   const only=trigger.hasAttribute('data-open-feedback'),name=trigger.dataset.report;
   dialog.classList.toggle('v2-settings--feedback',only);
   dialog.querySelector('#v2-settings-title').textContent=name?'Report this listing':only?'Send feedback':'Settings';
   const box=dialog.querySelector('.v2-settings-feedback');if(!only||!box)return;
   const form=box.querySelector('form'),input=form.elements.message;
   if(form.hidden){form.hidden=false;box.querySelector('.feedback-result').hidden=true;box.querySelector('.feedback-status').textContent='';}
   box.querySelector('label').textContent=name?'What’s wrong with this listing?':'Your idea or feedback';
   input.placeholder=name?'':'I’d like to see…';
   form.querySelector('button[type=submit]').textContent=name?'Send report':'Send feedback';
   box.querySelector('.feedback-result').textContent=name?'Thanks. Your report was sent.':'Thanks for sharing your feedback.';
   if(!input.value.trim()||input.value===prefill){prefill=name?`Listing report, ${name} (${location.pathname}): `:'';input.value=prefill;}
   setTimeout(()=>{input.focus();input.setSelectionRange(input.value.length,input.value.length);},0);
 });
 let pending;
 function setup(box){
 const form=box.querySelector('form'),input=form.elements.message,note=box.querySelector('.feedback-result'),status=box.querySelector('.feedback-status'),button=form.querySelector('button'),place=form.querySelector('.feedback-challenge');
 const key=script?.dataset.sitekey,endpoint=script?.dataset.endpoint;
 let nonce,previous,help,cancel=null,attempt=0;
 if(!key||!endpoint)return;
 function helper(){return help||=window.appshukCheckHelp(form,{kind:'feedback',subject:'AppShuk feedback',filled:'message',extra:'Emailing shows us your email address.',body:()=>input.value.trim(),retry:()=>{cancel?.();attempt++;button.disabled=false;input.readOnly=false;form.requestSubmit();}});}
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
   const slow=setTimeout(()=>{if(!done)helper().show('timeout');},12000);cancel=()=>{clearTimeout(slow);finish();};
   try{id=w.render(place,{sitekey:key,action:'appshuk_feedback',execution:'execute',appearance:'interaction-only','response-field':false,callback:t=>{clearTimeout(slow);finish(t);},'before-interactive-callback':()=>{clearTimeout(slow);helper().hide();},'expired-callback':()=>{clearTimeout(slow);finish();},'error-callback':()=>{clearTimeout(slow);finish();}});w.execute(id);}catch{clearTimeout(slow);finish();}
 });}
 function fail(txt){status.textContent=txt;}
 form.addEventListener('submit',async event=>{
   event.preventDefault();if(button.disabled)return;
   const message=input.value.trim();if(!message||(prefill&&message===prefill.trim())||message.length>1500){fail(prefill?'Add what’s wrong (up to 1,500 characters).':'Enter your idea or feedback (up to 1,500 characters).');input.focus();return;}
   if(message!==previous){nonce=crypto.randomUUID();previous=message;}
   button.disabled=true;input.readOnly=true;fail('Sending…');help?.hide();
   const mine=++attempt;let token='';
   try { token=await check();if(mine!==attempt)return;help?.hide();const r=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:nonce,message,token}),credentials:'omit',cache:'no-store',redirect:'error',signal:AbortSignal.timeout(11000)});
      if(mine!==attempt)return;
      if(r.status===202){help?.hide();form.reset();form.hidden=true;note.hidden=false;note.focus();return;}
      fail(r.status===429?'Too many tries. Wait a minute and try again.':'Couldn’t send your feedback. Your message is still here. Try again.');
   }catch(e){if(mine!==attempt)return;fail('');helper().show(token?'send':e.message==='spam check'?'error':'blocked');}
   finally{if(mine===attempt){input.readOnly=false;button.disabled=false;}}
 });
 button.disabled=false;
 }
 document.querySelectorAll('#feedback,[data-feedback]').forEach(setup);
})();
