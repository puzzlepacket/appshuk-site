(()=>{'use strict';
const source=document.currentScript, key=source?.dataset.updatesSitekey, endpoint='https://appshuk-updates-production.puzzlepacket.workers.dev/v1/signup';
if(!key)return;
const signedKey='appshuk-updates-signup-complete';let signed=false;
function isMarked(){for(const name of ['localStorage','sessionStorage'])try{if(window[name].getItem(signedKey)==='1')return true;}catch{}return false;}
function hideSignup(){signed=true;document.documentElement.dataset.appshukUpdatesSigned='1';}
function showSignup(){signed=false;delete document.documentElement.dataset.appshukUpdatesSigned;document.querySelectorAll('.updates-done').forEach(node=>node.remove());}
function mark(){for(const name of ['localStorage','sessionStorage'])try{window[name].setItem(signedKey,'1');break;}catch{}hideSignup();}
function unmark(){for(const name of ['localStorage','sessionStorage'])try{window[name].removeItem(signedKey);}catch{}showSignup();}
function consumeReturn(){
 const h=location.hash;
 if(h!=='#updates-unsubscribed')return false;
 unmark();
 try{history.replaceState(history.state,'',location.pathname+location.search);}catch{}
 return true;
}
function rememberSignup(box){
 const note=document.createElement('p');note.className='updates-done';note.tabIndex=-1;note.textContent='Thanks! We’ve received your request. If you’re already subscribed, your settings haven’t changed.';box.after(note);mark();note.focus({preventScroll:true});
}
if(!consumeReturn()&&isMarked())hideSignup();
window.addEventListener('hashchange',consumeReturn);
window.addEventListener('storage',e=>{if(e.key!==signedKey&&e.key!==null)return;if(isMarked())hideSignup();else showSignup();});
window.addEventListener('pageshow',e=>{if(consumeReturn())return;if(isMarked())hideSignup();else if(e.persisted)showSignup();});

let widgetLoader;
function loadWidget(){if(window.turnstile?.render)return Promise.resolve(window.turnstile);if(widgetLoader)return widgetLoader;
 widgetLoader=new Promise((resolve,reject)=>{const n=document.createElement('script');let timer=setTimeout(()=>{n.remove();delete window.appshukUpdatesTurnstileReady;reject(Error('timeout'));},12000);
 window.appshukUpdatesTurnstileReady=()=>{clearTimeout(timer);delete window.appshukUpdatesTurnstileReady;resolve(window.turnstile);};
 n.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=appshukUpdatesTurnstileReady';n.async=true;n.onerror=()=>{clearTimeout(timer);delete window.appshukUpdatesTurnstileReady;n.remove();reject(Error('widget'));};document.head.append(n);}).catch(e=>{widgetLoader=null;throw e;});return widgetLoader;
}
async function pass(place,hooks){const w=await loadWidget();if(!w?.render)throw Error('widget');return new Promise((resolve,reject)=>{let id,done=false;const t=setTimeout(()=>finish(),68000);const finish=token=>{if(done)return;done=true;clearTimeout(t);if(id!==undefined)try{w.remove(id)}catch{};if(token)resolve(token);else reject(Error('challenge'));};const slow=setTimeout(()=>{if(!done)hooks.slow();},12000);const end=token=>{clearTimeout(slow);finish(token);};hooks.cancel(()=>end());try{id=w.render(place,{sitekey:key,action:'appshuk_updates',execution:'execute',appearance:'interaction-only','response-field':false,callback:end,'before-interactive-callback':()=>{clearTimeout(slow);hooks.interactive();},'error-callback':()=>end(),'expired-callback':()=>end()});w.execute(id);}catch{end();}});}
for(const box of document.querySelectorAll('[data-updates]')){
 const form=box.querySelector('form'), button=form.querySelector('button[type=submit]'), email=form.querySelector('input[type=email]'), status=form.querySelector('[role=status]');
 const all=form.querySelector('[data-select-all]'), summary=form.querySelector('[data-choice-summary]'), details=form.querySelector('details'), options=[...form.querySelectorAll('[name=section]')];
 const chosen=()=>options.filter(x=>x.checked);
 const sync=()=>{const v=chosen();all.checked=v.length===options.length;all.indeterminate=v.length>0&&!all.checked;summary.textContent=all.checked?'All categories':v.length===1?v[0].nextElementSibling.textContent:v.length?`${v.length} selected`:'Choose at least one';};
 all.addEventListener('change',()=>{for(const opt of options)opt.checked=all.checked;sync();});for(const opt of options)opt.addEventListener('change',sync);sync();
 let help,cancel=null,attempt=0;
 const helper=()=>help||=window.appshukCheckHelp?.(form,{kind:'signup',subject:'AppShuk updates signup',filled:'details',extra:'We will add you by hand.',body:()=>`Please sign me up for AppShuk updates.\nEmail: ${email.value.trim()}\nCategories: ${chosen().map(x=>x.nextElementSibling.textContent).join(', ')}`,retry:()=>{cancel?.();attempt++;button.disabled=false;form.requestSubmit();}});
 form.addEventListener('submit',async event=>{event.preventDefault();if(button.disabled||signed)return;const picks=chosen();if(!picks.length){details.open=true;status.textContent='Choose at least one category or Select all.';options[0].focus();return;}button.disabled=true;status.textContent='Checking your request…';
 help?.hide();const mine=++attempt;let challenge='';
 try{challenge=await pass(box.querySelector('.updates-challenge'),{slow:()=>helper()?.show('timeout'),interactive:()=>help?.hide(),cancel:fn=>{cancel=fn;}});if(mine!==attempt)return;help?.hide();const res=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:email.value,sections:picks.map(x=>x.value),challenge}),credentials:'omit',cache:'no-store',redirect:'error',signal:AbortSignal.timeout(10000)});
 if(mine!==attempt)return;
 if(res.status===202){help?.hide();email.value='';status.textContent='';rememberSignup(box);}
 else if(res.status===429)status.textContent='Too many tries. Wait a minute and try again.';
 else status.textContent='Couldn’t save your request. Check your address and try again.';
 }catch(e){if(mine!==attempt)return;const h=helper();if(h){status.textContent='';h.show(challenge?'send':e.message==='challenge'?'error':'blocked');}else status.textContent='Couldn’t finish the spam check or save your request. Try again.';}finally{if(mine===attempt)button.disabled=false;}});
 button.disabled=false;
 if(box.dataset.updates==='search'){
  const host=document.querySelector('.browse[data-scope=search] .none-msg');const input=document.querySelector('.search.big .js-search');
  const link=()=>{const show=!!input?.value.trim()&&host&&!host.hidden;box.hidden=!show;};
  if(host){new MutationObserver(link).observe(host,{attributes:true,attributeFilter:['hidden'],childList:true});input?.addEventListener('input',link);link();}
 }
}
})();
