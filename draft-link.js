(() => {
  const box = document.querySelector('#draft-demo'), start=document.querySelector('#draft-start');
  const link=document.querySelector('#f-link'), desc=document.querySelector('#f-desc');
  const status=document.querySelector('#draft-status'), challenge=document.querySelector('#draft-challenge');
  const result=document.querySelector('#draft-result'), edit=document.querySelector('#draft-edit');
  if(!box||!start||!link||!desc||!status||!challenge||!result||!edit)return;
  const endpoint=box.dataset.draftEndpoint, sitekey=box.dataset.turnstileSitekey;
  if(!endpoint||!sitekey)return;
  const unable="We couldn't read that site. You can enter the details yourself.";
  let loading;
  function loadWidget(){
    if(window.turnstile?.render) return Promise.resolve(window.turnstile);
    if(loading)return loading;
    loading=new Promise((resolve,reject)=>{
      const script=document.createElement('script');let timer;
      const failed=()=>{clearTimeout(timer);script.remove();loading=null;reject(Error('could not start check'));};
      script.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';script.async=true;
      script.onload=()=>{if(typeof window.turnstile?.render!=='function')return failed();clearTimeout(timer);resolve(window.turnstile);};
      script.onerror=failed;timer=setTimeout(failed,8000);document.head.appendChild(script);
    });
    return loading;
  }
  async function withFreshChallenge(){
    const ts=await loadWidget();let widget,timeout;
    const planned=new Promise((ok,no)=>{
      const fail=()=>no(Error('spam check did not pass'));
      timeout=setTimeout(fail,55000);
      widget=ts.render(challenge,{sitekey,action:'appshuk_draft_description',execution:'execute',appearance:'interaction-only','response-field':false,callback:ok,'error-callback':fail,'expired-callback':fail,'timeout-callback':fail});
      ts.execute('#draft-challenge');
    });
    try{return await planned;}finally{clearTimeout(timeout);if(widget)ts.remove(widget);}
  }
  start.addEventListener('click',async()=>{
    if(start.disabled)return;
    const submittedLink=link.value.trim();result.hidden=true;edit.value='';status.textContent='';
    if(!submittedLink){status.textContent='Add your app link above first.';link.focus();return;}
    start.disabled=true;status.textContent='Checking the link…';
    try{
      const token=await withFreshChallenge();
      const res=await fetch(endpoint,{method:'POST',credentials:'omit',cache:'no-store',referrerPolicy:'no-referrer',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:submittedLink,challenge:token}),signal:AbortSignal.timeout(35000)});
      if(!res.ok)throw Error('no draft');
      const data=await res.json();if(typeof data.draft!=='string'||!data.draft.trim()||data.draft.length>440||link.value.trim()!==submittedLink)throw Error('no draft');
      edit.value=data.draft;result.hidden=false;status.textContent='Draft ready.';
    }catch{status.textContent=unable;desc.focus();}finally{start.disabled=false;}
  });
  document.querySelector('#draft-use')?.addEventListener('click',()=>{
    if(!edit.value.trim())return;
    desc.value=edit.value.trim();desc.dispatchEvent(new Event('input',{bubbles:true}));
    result.hidden=true;status.textContent='';desc.focus();
  });
})();
