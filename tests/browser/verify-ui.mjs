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

 const root=path.join(path.dirname(html),'examples');
 async function add(names) {
   const {root:dom}=await call('DOM.getDocument');
   const {nodeId}=await call('DOM.querySelector',{nodeId:dom.nodeId,selector:'#files'});
   await call('DOM.setFileInputFiles',{nodeId,files:names.map(f=>path.join(root,f))});
   for(let i=0;i<230;i++){if(await js('sources.length>0 && sources.every(s=>!s.busy)'))return;await sleep(50)}
   throw Error('Timed out waiting for file list');
 }
 await js("input.value='Compare inputs.';input.oninput();$('reviewToggle').click()");
 for(const [id,label] of Object.entries({codex:'Codex',claude:'Claude Code',grok:'Grok Build',gemini:'Gemini CLI'})){
    assert(await js("$('host').value='"+id+"';$('host').onchange();output.value.includes('"+label+"')&&!$('hostNote').hidden"));
 }
 await add(['poster.png','schedule.csv','poster.pdf','markers.wav','clip.webm','sign.txt']);
 const meta=await js("sources.map(s=>[s.kind,s.width||0,s.height||0,s.duration||0,s.warning||''])");
 console.log(meta);
 assert.deepEqual(meta.map(s=>s[0]),['image','table','document','audio','video','text']);
 assert.deepEqual(meta[0].slice(1,3),[750,510]);
 assert.deepEqual(meta[4].slice(1,3),[160,90]);
 assert(meta.every(s=>!s[4]));
 for(const j of [3,4])assert(Math.abs(meta[j][3]-2)<0.01);
 const prompt=await js("output.value");
 for(const part of ['S1 / image','S6 / text','19:00','18:30','poster.png','schedule.csv','Gallery closed today.','Copies count once.','independent reviewers']){
   assert.equal(prompt.includes(part),['S1 / image','S6 / text','Copies count once.','independent reviewers'].includes(part),part);
 }
 assert.equal(await js("routeFromFiles()"),"evidence");
 const run=(f,args=[])=>js('('+f.toString()+')(...'+JSON.stringify(args)+')');
 const checks=await run(function(){
   $('targets').open=true;
   $('goalW').value=750;$('goalH').value=510;$('goalT').value=2;$('goalT').oninput();
   return sources.map(targetChecks);
 });
 assert.deepEqual(checks,[['width matches','height matches'],[],[],['duration matches'],['width differs','height differs','duration matches'],[]]);
 assert(await js("output.value.includes('S5 preliminary check / width differs, height differs')"));
 for(const width of [320,390,768,1200]){
   await call('Emulation.setDeviceMetricsOverride',{width,height:1100,deviceScaleFactor:1,mobile:false});
   assert(await js('document.documentElement.scrollWidth<=document.documentElement.clientWidth'));
   if(width===390||width===1200){
     await js("$('files').scrollIntoView()");
     const snap=await call('Page.captureScreenshot',{format:'png'});
     fs.writeFileSync(path.join(tmp,'files-'+width+'.png'),Buffer.from(snap.data,'base64'));
   }
 }
 assert(await js("$('goalT').value=1.94;$('goalT').oninput();targetChecks(sources[3]).includes('duration differs')"));
 assert(await js("$('goalW').value=0;$('goalW').oninput();save.disabled&&!output.value"));
 assert(await js("$('clearTargets').click();!save.disabled&&targetChecks(sources[4]).length===0"));
 assert(await js("$('access').value='text';$('access').onchange();output.value.includes('only provided text')&&!output.value.includes('independent reviewers')"));
 assert(await js("$('access').value='local';$('team').value='solo';$('team').onchange();output.value.includes('Keep all tool work local')&&!output.value.includes('independent reviewers')"));
 assert(await js("$('fileList').querySelector('button').click();!output.value.includes('S1 /')&&output.value.includes('S2 /')"));
 assert(await js("$('clear').click();!sources.length&&$('sourcebox').hidden&&!output.value"));
 // Playback check uses only the generated fixture. The page itself inspects metadata.
 await js("const sample=document.createElement('input');sample.type='file';sample.id='sampleClip';sample.hidden=true;document.body.appendChild(sample);true");
 const {root:dom}=await call('DOM.getDocument');
 const {nodeId:picker}=await call('DOM.querySelector',{nodeId:dom.nodeId,selector:'#sampleClip'});
 await call('DOM.setFileInputFiles',{nodeId:picker,files:[path.join(root,'clip.webm')]});
 const playback=await run(async function(){
    const v=document.createElement('video'), c=document.createElement('canvas');
    const url=URL.createObjectURL($('sampleClip').files[0]);
    const once=event=>new Promise((resolve,reject)=>{
       const clock=setTimeout(()=>reject(Error('Unable to decode '+event)),4000);
       v.addEventListener(event,()=>{clearTimeout(clock);resolve()},{once:true});
    });
    try{
      const loaded=once('loadeddata');v.preload='auto';v.muted=true;v.src=url;await loaded;
      c.width=v.videoWidth;c.height=v.videoHeight;
      const ctx=c.getContext('2d',{willReadFrequently:true}), centers=[];
      for(const instant of [0.05,1.05,1.95]){
        const seeked=once('seeked');v.currentTime=instant;await seeked;ctx.drawImage(v,0,0);
        const data=ctx.getImageData(0,0,c.width,c.height).data;
        let sum=0,n=0;
        for(let i=0;i<data.length;i+=4){
           if(data[i]>180){n++;sum+=(i/4)%c.width}
        }
        if(!n||n>c.width*c.height/2)throw Error('Missing test target');
        centers.push(Math.round(sum/n));
      }
      return centers;
    }finally{v.removeAttribute('src');v.load();URL.revokeObjectURL(url);$('sampleClip').remove()}
 });
 assert(new Set(playback).size>=2);
 console.log('PASS. Three time samples, bright target x:',playback);
 const unusual=await run(async function(){
  input.value='Help';input.oninput();
  await addFiles([new File([new Uint8Array([0,1,2,3])],'<img onerror=alert(0)>.png')]);
  const untrusted=!output.value.includes('onerror')&&!$('fileList').querySelector('img')&&sources[0].kind==='unknown';
  $('clearFiles').click();
  await addFiles(Array.from({length:13},(_,i)=>new File(['not public'],'local'+i+'.txt')));
  const limit=sources.length===12&&$('fileNotice').textContent.includes('skipped');
  $('clearFiles').click();
  const reading=addFiles([new File(['sample'],'probe.txt')]);
  const busy=save.disabled&&!output.value;
  $('clear').click();await reading;
  return [untrusted,limit,busy,!sources.length&&!output.value];
 });
 assert.deepEqual(unusual,[true,true,true,true]);
 assert.deepEqual(errors,[]);assert.deepEqual(urls.filter(v=>!v.startsWith('file:')&&!v.startsWith('data:image/')&&!v.startsWith('blob:')),[]);
 console.log('PASS. Four profiles, six real input kinds, status, copy limits, privacy, removal, dimensions, timing, concurrency, responsive checks, no external page requests.');
} finally {if(ws)ws.close();chrome.kill('SIGTERM')}
