import {spawn} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {setTimeout as sleep} from 'node:timers/promises';
const html=process.argv[2], tmp=process.argv[3];
const data=fs.mkdtempSync(path.join(tmp,'chrome-')), port=path.join(data,'DevToolsActivePort');
const chrome=spawn('/usr/bin/google-chrome',['--headless=new','--disable-gpu','--no-first-run','--disable-background-networking','--disable-extensions','--disable-component-update','--disable-sync','--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+data,'about:blank'],{stdio:['ignore','ignore',fs.openSync(path.join(tmp,'browser.log'),'w')]});
let ws;
try {
 for(let i=0;i<75 && !fs.existsSync(port);i++)await sleep(100);
 if(!fs.existsSync(port))throw Error(fs.readFileSync(path.join(tmp,'browser.log'),'utf8').slice(0,400));
 const addr='http://127.0.0.1:'+fs.readFileSync(port,'utf8').split('\n')[0];
 const tab=(await (await fetch(addr+'/json/list')).json()).find(t=>t.type==='page');
 ws=new WebSocket(tab.webSocketDebuggerUrl);
 await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject});
 let ticket=0;
 const pending=new Map(),errors=[],urls=[];
 ws.onmessage=ev=>{const v=JSON.parse(ev.data);
 if(v.id){const [resolve,reject]=pending.get(v.id);if(v.error)reject(v.error);else resolve(v.result);pending.delete(v.id)}
 else if(v.method==='Runtime.exceptionThrown')errors.push(v.params.exceptionDetails.text);
 else if(v.method==='Network.requestWillBeSent')urls.push(v.params.request.url)};
 const call=(method,params={})=>new Promise((resolve,reject)=>{const id=++ticket;pending.set(id,[resolve,reject]);ws.send(JSON.stringify({id,method,params}))});
 async function js(expression){const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true,userGesture:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception.description);return r.result.value}
 await call('Page.enable');await call('Network.enable');await call('Runtime.enable');
 const url=pathToFileURL(html).href;
 await call('Page.navigate',{url});
 for(let i=0;i<75;i++){if(await js("document.readyState==='complete' && !!document.querySelector('#modes button')"))break; await sleep(80)}
 assert.equal(await js("document.documentElement.lang"),"en");
 assert.deepEqual(await js("[save.disabled,output.value,$('examples').children.length-1,$('modes').children.length]"),[true,'',7,5]);
 const evaluate = async (fn,args=[])=>js('('+fn.toString()+')(...'+JSON.stringify(args)+')');
 const result=await evaluate(function(){
   function metrics(text){return {words:text.trim().split(/\s+/).length,chars:text.length}}
   const summary=[],selected=[];
   const measure=(n,raw,manual)=>{
     $('guide').value=manual;input.value=raw;input.oninput();
     if(!output.value.endsWith(raw)) throw Error('missing task');
     const opt=[...$('guide').options].find(o=>$('selection').textContent.startsWith('Guide included: '+o.textContent));
     return {n,guide:opt?.value||'none',...metrics(output.value)};
   };
   for(const [label,q] of examples)summary.push(measure(label,q,'auto'));
   for(const [num,label,key,q] of situations){
     summary.push(measure(num,q,key));
     const auto=measure(num,q,'auto');selected.push({...auto,expected:key});
   }
   const simple=measure('simple','Write a friendly one-line thank you note.','auto');
   $('guide').value='auto';
   const big='Sunrise and rain Monday ☀️ hello! 1234\n'.repeat(4000);
   const stamp=(task,n)=>{
     const vals=[];
     for(let j=0;j<9;j++){
       const start=performance.now();
       for(let i=0;i<n;i++)task(i);
       const elapsed=(performance.now()-start)/n;
       if(j>=2)vals.push(Math.round(elapsed*1000)/1000);
     }
     const ordered=vals.slice().sort((a,b)=>a-b);
     return {ms:ordered[3],raw:vals};
   };
   function edit(i){input.value='Write a note for the community event '+i;input.oninput();if(!output.value.endsWith('event '+i))throw Error('stale prompt')}
   const empty=stamp(edit,45);
   $('include').value="Sunrise";$('avoid').value="impossibleX";$('width').value="75";$('limit').value='1';$('limit').oninput();
   $('reply').value=big;$('reply').oninput();
   const withDraft=stamp(edit,12);
   $('checkTab').click();
   const changingLimit=stamp(i=>{$('limit').value=String(i+1);$('limit').oninput();if(!$('report').textContent.includes('of '+(i+1)+' words'))throw Error('bad count')},12);
   const replyEdit=stamp(i=>{$('reply').value=big+i;$('reply').oninput();if(!$('stats').textContent.startsWith('28001 words'))throw Error($('stats').textContent)},6);
   return {summary,selected,simple,empty,withDraft,changingLimit,replyEdit,draftChars:big.length};
 });
 if(process.argv[5]){
 const test=JSON.parse(fs.readFileSync(process.argv[5],'utf8'));
 result.heldout=await evaluate(function(cases){
  $('resetLimits').click();$('resetReply').click();$('buildTab').click();$('guide').value='auto';
  return cases.map(({request,expected})=>{
    input.value=request;input.oninput();
    if(!output.value.endsWith(request))throw Error('lost request');
    const opt=[...$('guide').options].find(o=>$('selection').textContent.startsWith('Guide included: '+o.textContent));
    const alt=$('alternate');
    const second=alt&&!alt.hidden?alt.dataset.guide:'none';
    return {request,expected,guide:opt?.value||'none',second,words:output.value.trim().split(/\s+/).length,chars:output.value.length};
  })
 },[test]);
 }
 assert.deepEqual(errors,[]);assert.deepEqual(urls.filter(v=>!v.startsWith('file:')&&!v.startsWith('data:image/')),[]);
 const avg=ls=>Math.round(ls.reduce((sum,r)=>sum+r.chars,0)/ls.length);
 const matches=ls=>ls.filter(x=>x.expected===x.guide).length;
 console.log(JSON.stringify({mean32:avg(result.summary),mean7:avg(result.summary.slice(0,7)),simple:result.simple,selected:matches(result.selected),draftChars:result.draftChars,ms:[result.empty.ms,result.withDraft.ms,result.changingLimit.ms,result.replyEdit.ms],holdout:result.heldout?[matches(result.heldout),avg(result.heldout)]:null}));
 fs.writeFileSync(process.argv[4],JSON.stringify(result,null,2));
} finally {if(ws)ws.close();chrome.kill('SIGTERM')}
