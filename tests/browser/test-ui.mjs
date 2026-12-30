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
 const combo=await js('('+function(){
   const test=(v,m)=>{if(!v)throw Error(m)};
   $('clear').click();input.value='Write an email about the video.';input.oninput();
   const first=output.value;
   test(companion.options.length===12,'companion options');
   test(companion.querySelector('[value=communication]').disabled,'self overlap');
   companion.value='analysis';companion.onchange();
   test(output.value.includes(focused.analysis)&&output.value.includes(focused.communication),'joined checks');
   test(output.value.endsWith(input.value)&&output.value.includes('## Additional check'),'task placement');
   $('guide').value='analysis';$('guide').onchange();
   test(!companion.value&&!output.value.includes('## Additional check'),'dedup');
   $('guide').value='auto';$('guide').onchange();
   test(first===output.value,'reset selection');
   $('companionPanel').open=true;companion.value='evidence';companion.onchange();
   $('clear').click();
   test(!companion.value&&!$('companionPanel').open&&!lastRankText,'discard');
   input.value='Please compare the files.';input.oninput();
   $('team').value='split';$('team').onchange();
   $('access').value='local';$('access').onchange();
   test($('team').value==='solo'&&$('team').querySelector('[value=split]').disabled,'restriction');
   test(output.value.includes('Work in one session')&&!output.value.includes('give independent reviewers'),'no reader sharing');
   $('access').value='auto';$('access').onchange();$('team').value='auto';$('team').onchange();
   $('clear').click();return true
 }.toString()+')()');
 assert(combo);console.log('PASS. Secondary guide, deduplication, current-task reset and local review.');
 const mixed=await js('('+function(){
    const test=(v,m)=>{if(!v)throw Error(m)};
    $('clear').click();
    const text='Write an email about the video.';
    input.value=text; input.oninput();
    test($('alternate').dataset.guide==='production'&&!$('alternate').hidden,'missing secondary option');
    test($('selection').textContent.startsWith('Guide included: Writing and learning'),'wrong primary');
    test(!output.value.includes(guides.production),'two guides included');
    test(document.documentElement.scrollWidth<=document.documentElement.clientWidth,'overflow');
    $('alternate').click();
    test($('guide').value==='production'&&output.value.includes(guides.production),'switch');
    test(output.value.endsWith(text)&&$('alternate').hidden,'manual lost input');
    $('guide').value='auto';$('guide').onchange();
    input.value='Can you help me?';input.oninput();
    test($('alternate').hidden&&!$('alternate').dataset.guide,'stale secondary');
    test($('selection').textContent==='Core instructions','vague input');
    test($('expandGuide').hidden,'unexpected expansion');
    for(const [text,label] of [
      ['Create an interactive map where I can click each station.','production'],
      ['Pick up where we left off on the quilt.','continuity'],
      ['Design a fair comparison of two garden lights.','experiments']
    ]){
      $('clear').click();
      input.value=text;input.oninput();
      test(!$('expandGuide').hidden&&$('expandGuide').dataset.guide===label,'expansion '+label);
      test(output.value.includes(focused[label])&&!output.value.includes(guides[label]),'brief '+label);
      $('expandGuide').click();
      test(output.value.includes(guides[label])&&output.value.endsWith(text)&&$('expandGuide').hidden,'expand '+label);
    }
    $('clear').click();
    input.value='Design an interactive map with screen reader accessibility.';
    input.oninput();
    test(output.value.includes(guides.production)&&$('expandGuide').hidden,'full detail retained');
    test(document.documentElement.scrollWidth<=document.documentElement.clientWidth,'overflow after expansion');
    for(const [request,key,hint] of [
      ['Catch me up. We approved a walk on Sunday, then moved it to Monday. Lia still needs to confirm the meeting point.','continuity','Limit open items'],
      ['Write a silent three-shot storyboard for a short video of two neighbors sharing a ladder.','production','identifiable recipient']
    ]){
      $('clear').click();
      input.value=request; input.oninput();
      test(output.value.includes(hint)&&output.value.endsWith(request),'specific checks '+key);
      test($('expandGuide').dataset.guide===key,'specific expansion '+key);
      $('expandGuide').click();
      test(output.value.includes(hint)&&output.value.includes(guides[key]),'full guidance '+key);
      $('clear').click();
      test(!output.value&&!$('expandGuide').dataset.guide,'no stale hints '+key);
    }

    $('clear').click();
    return true;
 }.toString()+')()');
 assert.ok(mixed);
 console.log('PASS. One guide, alternative switch, manual reset, retention and abstention.');
 const imageBytes=(name)=>fs.readFileSync(path.join(path.dirname(html),'liora-skill/assets/liora-skill-'+name+'.png')).toString('base64');
 const iconDigest=await js("document.querySelector('link[rel=icon]').getAttribute('href')");
 assert.ok(iconDigest==='data:image/png;base64,'+imageBytes("icon"));
 const expectedHTML=fs.readFileSync(html,'utf8');
 for(const scheme of ['dark','light']){
   await call('Emulation.setEmulatedMedia',{features:[{name:'prefers-color-scheme',value:scheme}]});
   for(const [width,height] of [[320,720],[390,844],[768,920],[1200,860]]){
     await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<500});
     await sleep(100);
     const state=await js('('+ (async function(){
       const logo=document.querySelector('header .brand img');
       await logo.decode();
       const bounds=logo.getBoundingClientRect(),badge=document.querySelector('.local').getBoundingClientRect();
       return {src:logo.currentSrc, width:bounds.width,height:bounds.height,alt:logo.alt,visible:bounds.left>=0 && bounds.right<badge.left && bounds.bottom<=document.querySelector('header').getBoundingClientRect().bottom, fits:document.documentElement.scrollWidth<=document.documentElement.clientWidth, bg:getComputedStyle(document.querySelector("header")).backgroundColor};
     }).toString()+')()');
     assert.ok(state.src==='data:image/png;base64,'+imageBytes('for-'+scheme),'wrong logo asset');
     assert.ok(state.fits && state.visible && state.width>=120 && Math.abs(state.width/state.height-3)<0.02);
     assert.equal(state.alt,'liora-skill');assert.equal(state.bg,scheme==='dark'?'rgb(14, 40, 41)':'rgba(0, 0, 0, 0)');
     if([320,390,1200].includes(width)){
       const shot=await call('Page.captureScreenshot',{format:'png',clip:{x:0,y:0,width,height:width===320?195:Math.min(height,680),scale:1}});
       fs.writeFileSync(path.join(tmp,scheme+'-'+width+'.png'),Buffer.from(shot.data,'base64'));
     }
   }
   console.log('PASS',scheme,'header, logo bytes, image dimensions, accessible name and viewport fit, 320 / 390 / 768 / 1200.');
 }
 assert.equal(await js("document.images.length"),1);
 assert.ok(await js("!skill.includes('<img') && !skill.includes('assets/') && !skill.includes('data:image')"));
 console.log('PASS. Header only, matching favicon and clean prompt.');
 const body=fs.readFileSync(path.join(path.dirname(html),'liora-skill','SKILL.md'),'utf8').replace(/^---\n[\s\S]*?\n---\n\n/,'').trim();
 assert.ok(body.includes('Start at the finish'));assert.ok((await js("skill")).includes('Start at the finish'));
 const mapped=await js("guides"); assert.equal(Object.keys(mapped).length,11);
 for(const [name,part] of Object.entries(mapped))assert.equal(part,fs.readFileSync(path.join(path.dirname(html),'liora-skill','references',name+'.md'),'utf8').trim());
 
 for(const [width,height] of [[320,780],[390,844],[768,920],[1200,860]]){
  await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<500});
  await sleep(120);
  const box=await js("[document.documentElement.scrollWidth,document.documentElement.clientWidth,document.documentElement.scrollHeight]");
  assert.equal(box[0],box[1]);console.log('Layout',...box);
  if([1200,390].includes(width)){
   const shot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width,height:Math.max(height,box[2]),scale:1}});
   fs.writeFileSync(path.join(tmp,width+'.png'),Buffer.from(shot.data,'base64'));
  }
 }
 const guide2=fs.readFileSync(path.join(path.dirname(html),'Second-Look.md'),'utf8');
 assert.equal(await js("editGuide"),guide2);
 assert.deepEqual(await js("input.value='Please revise my short draft.';update();const prior=output.value;$('secondLook').click();const a=[prior!==output.value,output.value.includes(editGuide),!$('draftHelp').hidden];$('clear').click();a.concat([!$('secondLook').checked,$('draftHelp').hidden])"),[true,true,true,true,true]);
 console.log('PASS. Optional revision guide and reset.');
 const situationsChecked=await js('('+function(){
   const all=$('situation');const found=new Set();
   if(all.options.length!==25||situations.length!==25)throw Error("case count");
   for(let i=0;i<25;i++){
     $('clear').click();$('scenarios').open=true;all.selectedIndex=i;all.onchange();
     const [k,n,g,q]=situations[i];
     if($('sampleText').textContent!==q||input.value)throw Error("preview");
     $('useCase').click();
     if(input.value!==q||$('guide').value!==g||!output.value.includes(guides[g])||!output.value.endsWith(q)||$('scenarios').open||save.disabled)throw Error('failed '+k);
     $('guide').value='auto';$('guide').onchange();
     if(rankGuides(q)[0]!==g || !$('selection').textContent.startsWith('Guide included: '+guideNames.get(g)))throw Error('Auto guide mismatch '+k);
     found.add(q)
   }
   input.value='personal task';input.oninput();const before=output.value;
   const confirmOld=window.confirm;window.confirm=()=>false;$('useCase').click();if(input.value!=='personal task'||output.value!==before)throw Error("replacement");
   window.confirm=()=>true;$('limit').value="56";$('limit').oninput();$('useCase').click();
   if(!output.value.includes("56 whitespace-separated words"))throw Error("preserved constraints");
   window.confirm=confirmOld;$('resetLimits').click();$('clear').click();return found.size;
 }.toString()+')()');
 assert.equal(situationsChecked,25);console.log('PASS. 25 examples, cancellation, replacement, limits and matching guide.');
 const result=await js('('+function(){
  let count=0;const unique=new Set();
  for(let i=1;i<=7;i++){
   $('examples').children[i].click();
   for(let j=0;j<5;j++){
    $('modes').children[j].click();
    if(save.disabled||!output.value.endsWith(examples[i-1][1])||!output.value.includes(choices[j][2])||!output.value.includes(skill)||$('hint').textContent!==choices[j][1]||document.querySelectorAll('#modes [aria-pressed=true]').length!==1)throw Error('state');
    count++;unique.add(output.value);
   }
  }
  $('clear').click();input.value='   ';input.oninput();if(!save.disabled)throw Error('whitespace');
  input.value='Save my text <img src=bad> $1';input.oninput();window.confirm=()=>false;$('examples').children[1].click();
  return [count,unique.size,input.value,document.querySelectorAll('img:not(header .brand img)').length,mode];
 }.toString()+')()');
 assert.deepEqual(result,[35,35,'Save my text <img src=bad> $1',0,0]);
 console.log('Examples and modes:',result.slice(0,2));
 const more=await js('('+function(){
   const write=(name,s)=>{$(name).value=s;$(name).oninput()};
   const test=(b,k)=>{if(!b)throw Error(k)};
   const val=(choice)=>{$('guide').value=choice;$('guide').onchange()};
   write('request','Please debug my Python code.');
   test(output.value.includes(guides.engineering),'routing');
   Object.entries(guides).forEach(([name,text])=>{val(name);test(output.value.includes(text),name)});
   val('none');test(output.value.includes(concise)&&!output.value.includes(skill),'short mode');
   val('auto');write('limit','5');write('include','Monday\nAM');write('avoid','secret');
   test(output.value.includes('at most 5')&&output.value.includes('Monday')&&output.value.includes('secret'),'output limits');
   $('checkTab').click();test($('buildView').hidden&&!$('checkView').hidden,'reply tab');
   write('reply','Next MONDAY 10 am');test($('report').dataset.ok==='yes'&&$('fixBox').hidden,'valid answer');
   write('reply','I will send the Secret tomorrow');
   test($('report').dataset.ok==='no'&&$('report').textContent.includes('Over')&&$('report').textContent.includes('Missing')&&$('report').textContent.includes('avoid'),'mismatch');
   test(!$('fixBox').hidden&&$('fixText').value.includes('Monday')&&!$('fixText').value.includes('I will send'),'revision request excludes pasted text');write('avoid','mon');test(save.disabled&&$('limitStatus').dataset.ok==='no'&&!output.value,'conflict');
   write('avoid','');write('limit','0');test(save.disabled,'range');
   write('limit','10');write('include','<img src=bad>');
   test(!document.querySelector('img:not(header .brand img)')&&$('report').textContent.includes('<img src=bad>'),'safe text');
   $('resetLimits').click();$('resetReply').click();$('buildTab').click();
   test(!$('buildView').hidden&&$('checkView').hidden&&!$('reply').value&&!save.disabled,'restore');
   test(!output.value.includes('## Output limits'),'cleared');
   write('width','85');write('lines','1');write('reply','A'.repeat(85)+'\n');
   test($('report').dataset.ok==='yes'&&output.value.includes('recount'),'boundary and check');
   write('reply','A'.repeat(86));test($('report').dataset.ok==='no'&&$('report').textContent.includes('86'),'excess width');
   write('reply','Two\nlines');test($('report').dataset.ok==='no','excess lines');
   write('include','A'.repeat(86));test(save.disabled,'impossible limit');
   $('resetLimits').click();$('resetReply').click();
   for(const [term,key] of [['benchmark','experiments'],['unit tests','verification'],['catch up','continuity'],['video','production']]){
     write('request',term);test(output.value.includes(guides[key]),'topic '+key)
   }
   return true;
 }.toString()+')()');
 assert.ok(more);
 for(const [width,height] of [[320,780],[390,844],[768,920],[1200,860]]){
  await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<500});
  await js("$('checkTab').click();$('constraints').open=true;$('limit').value='5';$('reply').value='A quick test of the reply checker';update()");
  await sleep(45);
  assert.ok(await js("document.documentElement.scrollWidth<=document.documentElement.clientWidth"),'reply view overflow');
  if(width===1200){
   const shot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
   fs.writeFileSync(path.join(tmp,'checker.png'),Buffer.from(shot.data,'base64'));
  }
  await js("$('resetLimits').click();$('resetReply').click();$('constraints').open=false;$('buildTab').click()");
 }
 console.log('PASS. 11 guide bodies, manual overrides, short mode, shared limits, conflict, unsafe text, reply layout.');
 const splitCheck=await js('('+(async function(){
   const assertCase=(ok,key)=>{if(!ok)throw Error(key)};
   const write=(key,text)=>{$(key).value=text;$(key).oninput()};
   const pick=n=>{$('whichSection').value=n;$('whichSection').onchange()};
   $('checkTab').click();$('sections').open=true;$('resetLimits').click();
   Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async t=>{window.textOnly=t}}});
   const privatePart="Private handoff\nUnconfirmed payer name.",publicPart="Swap or play\nFree on Sunday.";
   for(const [left,right,n] of [[privatePart,publicPart,'2'],[publicPart,privatePart,'1']]){
    write('reply',left+'\n\n---\n\n'+right);assertCase($('copySection').disabled,'no automatic selection');
    pick(n);assertCase($('partPreview').value===publicPart,'preview');await $('copySection').onclick();
    assertCase(window.textOnly===publicPart,'copy section only');
    write('avoid','swap');assertCase($('copySection').disabled,'forbidden phrase');write('avoid','');
    pick(n==='1'?'2':'1');assertCase($('partPreview').value===privatePart,'explicit alternative')
   }
   for(const val of ['none','---\nempty','one\n---\ntwo\n---\nthree','text --- text','one\n---\n  ']){
    write('reply',val);assertCase(!$('partPreview').value&&$('copySection').disabled,'bad divider')
   }
   write('reply',privatePart+'\n---\n'+publicPart);pick('2');navigator.clipboard.writeText=async()=>{throw Error('blocked')};
   await $('copySection').onclick();const box=$('partPreview');assertCase(box.selectionStart===0&&box.selectionEnd===publicPart.length,'selection');
   $('resetReply').click();assertCase(!box.value&&$('copySection').disabled,'clean up');
   $('sections').open=false;$('buildTab').click();return true;
 }).toString()+')()');
 assert.equal(splitCheck,true); console.log('PASS. Preview, two section orders, ambiguous split, exclusion, clipboard refusal, reset.');
 const copied=await js('('+ (async function(){
   Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async t=>{window.savedText=t}}});
   await save.onclick();const success=window.savedText===output.value && $('status').textContent.startsWith('Copied.');
   $('limit').value='2';$('reply').value='my private draft';update();
   await $('copyFix').onclick();if(window.savedText!==$('fixText').value||window.savedText.includes('private'))throw Error('revision privacy');
   navigator.clipboard.writeText=async()=>{throw Error('denied')};
   await $('copyFix').onclick(); if(!$('fixPreview').open||!$('fixText').selectionEnd)throw Error('revision fallback');
   $('resetLimits').click();$('resetReply').click();await save.onclick();const fallback=$('preview').open && output.selectionStart===0 && output.selectionEnd===output.value.length;
   $('clear').click();return [success,fallback,save.disabled,input.value,output.value];
 }).toString()+')()');
 assert.deepEqual(copied,[true,true,true,'','']);
 const versionChecks=await js('('+function(){
 let seed=12588;
 function pick(a){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return a[seed%a.length]}
 function check(ok,key){if(!ok)throw Error(key)}
 $('resetLimits').click();
 $('clear').click();
 const units=['a','\u00a0','\u001f','\n','\n','\n','\t','\f',' ','\ufffe','\u2000','\u200b','\u2028','\u2029','\u202f','\ufeff','\uD83D\uDD17','\uD83D','\uDE00','\u2764\ufe0f','\u0301','\u3000','\v','---','😃','\r\n'];
 for(let n=0;n<500;n++){
   const value=Array.from({length:n%79},()=>pick(units)).join('')+(n%3===0?'\n---\nZ ':n%4===0?'\n   ---  \n\n  Q\n\n':'');
   $('reply').value=value;$('reply').oninput();
   const t=$('reply').value,rows=t?t.replace(/\n$/,'').split('\n'):[];
   const numbers=[t.trim()?t.trim().split(/\s+/).length:0,Array.from(t).length,rows.length,Math.max(0,...rows.map(r=>Array.from(r).length))];
   check(JSON.stringify($('stats').textContent.match(/\d+/g).map(Number))===JSON.stringify(numbers),'counts '+JSON.stringify(t));
   const parts=t.split(/^[ \t]*---[ \t]*$/m).map(s=>s.replace(/^(?:[ \t]*\n)+|(?:\n[ \t]*)+$/g,''));
   const valid=parts.length===2&&parts.every(k=>k.trim());
   check($('whichSection').disabled===!valid,'validity '+JSON.stringify(t));
   if(valid){
      for(const id of [1,2]){$('whichSection').value=String(id);$('whichSection').onchange();check($('partPreview').value===parts[id-1],'preview '+JSON.stringify(t))}
   }
 }
 $('resetReply').click();
 check(!$('partPreview').value&&!$('whichSection').value&&$('copySection').disabled,'clear stale selection');
 for(const [name,request] of examples){
    input.value=request;input.oninput();
    check($('promptSize').textContent.includes(output.value.trim().split(/\s+/).length+' words'),'length');
 }
 $('clear').click();
 input.value='Write a short invitation to dinner.';input.oninput();
 check($('selection').textContent.includes('Focused')&&!output.value.includes(guides.communication),'focused');
 const compact=output.value;
 $('guide').value='communication';$('guide').onchange();
 check(output.value.includes(guides.communication)&&output.value.length>compact.length,'manual');
 $('guide').value='auto';$('guide').onchange();
 check(output.value===compact,'auto');
 $('reply').value='Internal message\n---\nOpen to the public';$('reply').oninput();
 $('whichSection').value='2';$('whichSection').onchange();
 $('avoid').value='public';$('avoid').oninput();
 check($('copySection').disabled,'phrase change');
 $('avoid').value='';$('avoid').oninput();
 check(!$('copySection').disabled,'release');
 $('reply').value='Revised text\n---\nPrivate';$('reply').oninput();
 check(!$('partPreview').value&&$('copySection').disabled,'no stale preview');
 $('resetReply').click();$('resetLimits').click();
 const large='abc '.repeat(17000)+'\nKeep punctuation intact!';
 input.value=large;input.oninput();
 check(output.value.endsWith(large),'large request changed');
 $('clear').click();
 return true;
 }.toString()+')()');
 assert.equal(versionChecks,true);console.log('PASS. 500 Unicode and divider comparisons. Focused and full mode, stale state, 68k request, displayed word count.');
 assert.deepEqual(errors,[]); assert.deepEqual(urls.filter(v=>!v.startsWith('file:') && !v.startsWith('data:image/png;base64,')).map(v=>v.slice(0,120)),[]);
 assert.equal(await js("document.images.length"),1);
 console.log('PASS. Embedded instructions, mock clipboard, denied clipboard fallback, reset, and offline behavior.');
} finally {if(ws)ws.close();chrome.kill('SIGTERM')}
