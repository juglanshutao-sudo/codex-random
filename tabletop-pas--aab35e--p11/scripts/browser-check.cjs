/* Node 22+, Chromium / Chrome. No npm dependencies. */
'use strict';
const fs=require('node:fs'), os=require('node:os'), path=require('node:path');
const {spawn,spawnSync}=require('node:child_process');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..'), out=path.resolve(process.argv[2]||path.join(root,'evidence'));
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'pas-browser-'));
fs.mkdirSync(out,{recursive:true});
const candidates=[process.env.CHROME_BIN,process.env.CHROME_PATH,'google-chrome','chromium','chromium-browser'].filter(Boolean);
const binary=candidates.find(c=>!spawnSync(c,['--version'],{stdio:'ignore'}).status && !spawnSync(c,['--version'],{stdio:'ignore'}).error);
if(!binary) throw new Error('Set CHROME_BIN to a Chromium executable');
const child=spawn(binary,['--headless=new','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--allow-file-access-from-files','--remote-debugging-port=0','--user-data-dir='+temp,'about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function waitUntil(fn) {
  for(let i=0;i<150;i++){const v=await fn();if(v)return v;await sleep(80);}
  throw Error('Browser state timed out');
}
async function main(){
  const port=await waitUntil(()=>{try{return fs.readFileSync(path.join(temp,'DevToolsActivePort'),'utf8').split('\n')[0]}catch{return ''}});
  const targets=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json();
  const ws=new WebSocket(targets.find(t=>t.type==='page').webSocketDebuggerUrl);
  await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});
  const pending=new Map(), errors=[];let id=0;
  ws.onmessage=e=>{
    const m=JSON.parse(e.data);
    if(m.id && pending.has(m.id)){const {ok,no}=pending.get(m.id);pending.delete(m.id);if(m.error)no(Error(m.error.message));else ok(m.result);}
    if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);
  };
  const send=(method,params={})=>new Promise((ok,no)=>{pending.set(++id,{ok,no});ws.send(JSON.stringify({id,method,params}));});
  async function js(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true,userGesture:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value;}
  const viewport=(width,height)=>send('Emulation.setDeviceMetricsOverride',{width,height,screenWidth:width,screenHeight:height,deviceScaleFactor:1,mobile:false});
  async function navigate(file,ready){await send('Page.navigate',{url:process.env.P11_BASE_URL ? new URL(file,process.env.P11_BASE_URL).href : pathToFileURL(path.join(root,file)).href});await waitUntil(()=>js(ready));await js('document.fonts.ready.then(()=>true)');}
  async function shot(file){const r=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});fs.writeFileSync(path.join(out,file),Buffer.from(r.data,'base64'));}
  const click=id=>js('document.getElementById('+JSON.stringify(id)+').click()');
  await send('Page.enable');await send('Runtime.enable');await viewport(1365,960);
  await navigate('index.html','document.querySelector("#sectionname")?.textContent==="试水"');
  assert.equal(await js('document.querySelectorAll("#scenes button").length'),6);await shot('desktop.png');
  const seek=async beat=>js('document.querySelector("#seek").value='+JSON.stringify(String(beat))+';document.querySelector("#seek").dispatchEvent(new Event("input"))');
  const releases=[[11.125,'乙留指'],[21.625,'甲留指'],[41.125,'乙留指'],[60.125,'甲留指'],[76.125,'乙留指'],[90.125,'甲留指']];
  for(const motion of ['reduce','no-preference']){
    await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:motion}]});
    for(const [beat,holder] of releases){
      await seek(beat);
      assert.equal(await js('document.querySelector("#contact").textContent'),holder);
      assert.deepEqual(await js('[...document.querySelectorAll(".hand.touched")].map(h=>h.id)'),[holder==='甲留指'?'handL':'handR']);
    }
    await seek(95.875);assert.match(await js('document.querySelector("#next").textContent'),/收束/);
    await seek(96);assert.equal(await js('document.querySelector("#next").textContent'),'全曲结束');
  }
  for(const [beat,n,half,onset] of [[2,'3','前半','3'],[4.5,'5','后半','3'],[5.125,'6','前半','3'],[19.5,'4','后半','4 后半'],[21.625,'6','后半','6 后半'],[95.875,'16','后半','13']]){
    await seek(beat);assert.deepEqual(await js('["count","half","onset"].map(id=>document.getElementById(id).textContent)'),[n,half,onset]);
  }
  await seek(0);
  await click('play');await sleep(350);await click('play');
  assert.ok(await js('Number(document.querySelector("#seek").value)>0'),'playback advances');
  const paused=await js('document.querySelector("#seek").value');await sleep(150);assert.equal(await js('document.querySelector("#seek").value'),paused);
  await js('document.querySelector("#tempo").value="study";document.querySelector("#tempo").dispatchEvent(new Event("change"))');
  assert.match(await js('document.querySelector("#clock").textContent'),/2:40/);
  await js('document.querySelectorAll("#scenes button")[3].click()');await click('step');await click('step');
  assert.equal(await js('document.querySelector("#contact").textContent'),'甲乙共握');await shot('overlap.png');
  await click('step');assert.equal(await js('document.querySelector("#move").textContent'),'绕甲转');
  await click('prev');assert.equal(await js('document.querySelector("#contact").textContent'),'甲乙共握');
  await js('document.querySelector("#seek").value="63.875";document.querySelector("#seek").dispatchEvent(new Event("input"))');
  await click('repeat');await click('play');await sleep(550);await click('play');
  assert.equal(await js('document.querySelector("#sectionname").textContent'),'避雨');
  assert.ok(await js('Number(document.querySelector("#seek").value)<50'),'loop wraps into same section');
  await click('repeat');await click('audible');
  await click('play');await sleep(180);await click('play');assert.equal(await js('document.querySelector("#audible").checked'),true);
  await click('audible');await js('document.querySelector("#seek").value="96";document.querySelector("#seek").dispatchEvent(new Event("input"))');
  assert.equal(await js('document.querySelector("#move").textContent'),'终止');await click('play');await sleep(200);await click('play');
  assert.equal(await js('document.querySelector("#sectionname").textContent'),'试水');
  for(const [id,expected] of [['short','甲留指'],['long','乙留指']]){
    await click(id);assert.equal(await js('document.querySelector("#tempo").value'),'study');
    await waitUntil(()=>js('document.querySelector("#contact").textContent==="甲乙共握"'));
    await click('play');assert.equal(await js('document.querySelector("#contact").textContent'),'甲乙共握');
    await shot('guide-'+id+'.png');await click('play');
    await waitUntil(()=>js('document.querySelector("#move").textContent==="接稳"'));
    assert.equal(await js('document.querySelector("#contact").textContent'),expected);
    assert.equal(await js('document.querySelector("#play").textContent'),'↺ 再练');
    await click('play');await sleep(140);await click('exitlesson');
    assert.equal(await js('document.querySelector("#exitlesson").hidden'),true);
  }
  const snapshots=[4.5,21.625,37.5,56.5,75.125,95.875];
  for(const [width,height] of [[1365,960],[390,844],[320,740]]){
    await viewport(width,height);
    for(const [index,beat] of snapshots.entries()){
      await seek(beat);await js('window.scrollTo(0,0)');
      assert.ok(await js('document.documentElement.scrollWidth<=innerWidth'),'width '+width+' section '+index);
      assert.ok(await js('document.querySelector("#landmark").textContent.length>8'),'landmark context');
      if(width<500)assert.ok(await js('(()=>{const n=document.querySelector("#marks .mark");return parseFloat(getComputedStyle(n).fontSize)*n.getScreenCTM().a>=11.5})()'),'small-screen landmark size');
      if(width!==320)await shot('phrase-'+(index+1)+'-'+width+'.png');
    }
  }
  await viewport(390,844);await js('document.querySelectorAll("#scenes button")[1].click();window.scrollTo(0,0)');
  assert.ok(await js('document.documentElement.scrollWidth<=window.innerWidth'),'mobile horizontal overflow');await shot('mobile.png');
  await viewport(1365,960);await navigate('parts/hand-a.html','document.querySelectorAll(".sheet").length===6 && document.title.includes("甲手")');
  assert.equal(await js('document.querySelectorAll("tbody tr").length'),46);await shot('part-a.png');
  for(const file of ['duet','hand-a','hand-b','practice']){
    await navigate('parts/'+file+'.html',file==='practice'?'document.querySelectorAll("figure").length===8':'document.title.includes("'+({duet:'合谱','hand-a':'甲手','hand-b':'乙手'})[file]+'") && document.querySelectorAll(".sheet").length===6');
    await shot('paper-'+file+'.png');
    const print=await send('Page.printToPDF',{printBackground:true,preferCSSPageSize:true});
    fs.writeFileSync(path.join(out,'paper-'+file+'.pdf'),Buffer.from(print.data,'base64'));
  }
  await navigate('parts/mat.html','!!document.querySelector("svg") && document.title.includes("桌垫")');
  const pdf=await send('Page.printToPDF',{printBackground:true,preferCSSPageSize:true});
  fs.writeFileSync(path.join(out,'table-mat.pdf'),Buffer.from(pdf.data,'base64'));
  assert.equal(errors.length,0,errors.join('\n'));
  fs.writeFileSync(path.join(out,'browser-result.json'),JSON.stringify({desktop:[1365,960],mobile:[390,844],checks:['six phrases at three widths','two guided rehearsals with live pause/resume and restart','current beat vs paper onset','small-screen label pixels','three print scores and eight-frame practice card','six releases in both motion modes','end cue','play/pause','slow tempo','jump/next/previous','overlap','pivot','scene repeat','sound toggle','finish/replay','paper part and mat','mobile overflow'],runtimeErrors:errors},null,2));
  ws.close();console.log('P11 browser checks passed; evidence in '+out);
}
main().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{child.kill();await sleep(200);try{fs.rmSync(temp,{recursive:true,force:true})}catch{}});
