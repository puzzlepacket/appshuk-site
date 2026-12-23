import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import assert from 'node:assert/strict';
import test from 'node:test';
const source=readFileSync(new URL('../assets/appshuk-analytics.js',import.meta.url),'utf8');
function boot({store=new Map(),origin='https://theappshuk.com',search='',ua='Mozilla/5.0 Safari',webdriver=false,framed=false,skip=false,day='2026-12-22'}={}) {
 const w={},handlers={},script=[],requests=[]; w.self=w;w.top=framed?{}:w;
 const localStorage={getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v),removeItem:k=>store.delete(k)};
 const gc={filter:()=>skip, url(v){assert.equal(v.path,'/metric/engaged-browser-day');assert.equal(v.title,'Engaged browser-day');assert.equal(v.event,true); assert.equal(v.no_session,true);assert.equal(v.referrer,'');return 'https://theappshuk.goatcounter.com/count?p=%2Fmetric%2Fengaged-browser-day&q=sample';}};
 w.goatcounter=gc;
 runInNewContext(source,{window:w,localStorage,URL,URLSearchParams,Date,location:{origin,search},navigator:{userAgent:ua,webdriver,sendBeacon:u=>{requests.push(u);return true}},Intl:{DateTimeFormat:class{format(){return day}}},document:{visibilityState:'visible',createElement:()=>({dataset:{}}),head:{append:s=>script.push(s)},addEventListener:(name,fn)=>{handlers[name]=fn}}});
 return {script,requests,store,event:(type,opts={})=>handlers[type]?.({type,isTrusted:true,...opts})};
}
test('review, staging, framed, and named bot visits never load the external tracker',()=>{
 const a=boot({search:'?review=1'});assert.equal(a.script.length,0);assert.equal(boot({store:a.store}).script.length,0);
 assert.equal(boot({store:a.store,search:'?review=0'}).script.length,0);assert.equal(boot({store:a.store}).script.length,1);
 for(const args of [{origin:'https://appshuk-review.puzzlepacket.workers.dev'},{webdriver:true},{framed:true},{ua:'ChatGPT-User/1.0'},{ua:'Googlebot/2.0'}]) assert.equal(boot(args).script.length,0,JSON.stringify(args));
});
test('one trusted engagement per stored day, with no query or identity in the event',()=>{
 const a=boot();assert.equal(a.requests.length,0);a.event('click',{isTrusted:false});a.event('keydown',{key:'h'});assert.equal(a.requests.length,0);
 a.event('keydown',{key:'Tab'});a.event('click');assert.equal(a.requests.length,1);assert.equal(new URL(a.requests[0]).searchParams.has('q'),false);
 const b=boot({store:a.store});b.event('click');assert.equal(b.requests.length,0);
 const c=boot({store:a.store,day:'2026-12-23'});c.event('click');assert.equal(c.requests.length,1);assert.deepEqual([...c.store],[['appshuk-last-engagement-day','2026-12-23']]);
 const opted=boot({skip:true});opted.event('click');assert.equal(opted.requests.length,0);
});
