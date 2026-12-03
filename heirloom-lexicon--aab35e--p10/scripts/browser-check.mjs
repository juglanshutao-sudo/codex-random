// Node 22+, an installed Chrome/Chromium, and a local HTTP server. No npm dependencies.
import { spawn } from "node:child_process";
import { access, mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
const base=new URL((process.argv[2]||"http://127.0.0.1:8080/").replace(/\/?$/, "/"));
const out=process.argv[3]||"evidence/browser";
const candidates=[process.env.CHROME_BIN,"/usr/bin/google-chrome","/opt/google/chrome/chrome","/usr/bin/chromium","/usr/bin/chromium-browser"].filter(Boolean);
let exe;
for(const path of candidates){try{await access(path);exe=path;break}catch{}}
if(!exe)throw Error("Chrome executable missing; pass CHROME_BIN");
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
await mkdir(out,{recursive:true});
const profile=await mkdtemp(join(tmpdir(),"ferry-chrome-"));
const proc=spawn(exe,["--headless=new","--disable-dev-shm-usage","--no-sandbox","--no-first-run","--remote-debugging-port=0","--user-data-dir="+profile,"about:blank"],{stdio:"ignore"});
let ws;
try {
 let port;
 for(let k=0;k<120;k++){try{port=(await readFile(join(profile,"DevToolsActivePort"),"utf8")).split("\n")[0];break}catch{await wait(100)}}
 if(!port)throw Error("Chrome startup timed out");
 const targets=await (await fetch("http://127.0.0.1:"+port+"/json/list")).json();
 ws=new WebSocket(targets.find(t=>t.type==="page").webSocketDebuggerUrl);
 await new Promise((ok,bad)=>{ws.onopen=ok;ws.onerror=bad});
 let seq=0;const awaiting=new Map();const errors=[];
 ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.method==="Runtime.exceptionThrown")errors.push(m.params.exceptionDetails.text);
 if(awaiting.has(m.id)){const f=awaiting.get(m.id);awaiting.delete(m.id);m.error?f.bad(Error(m.error.message)):f.ok(m.result)}};
 function send(method,params={}){return new Promise((ok,bad)=>{const id=++seq;awaiting.set(id,{ok,bad});ws.send(JSON.stringify({id,method,params}))})}
 async function js(expression){const r=await send("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value}
 async function ready(expression){for(let k=0;k<100;k++){if(await js(expression))return;await wait(70)}throw Error("Page condition failed: "+expression)}
 async function nav(path){const url=new URL(path,base).href;const r=await send("Page.navigate",{url});if(r.errorText)throw Error(r.errorText);await ready("location.href==="+JSON.stringify(url)+"&&document.readyState==='complete'");await js("document.fonts.ready.then(()=>true)")}
 async function shot(name){const r=await send("Page.captureScreenshot",{format:"png",fromSurface:true});await writeFile(join(out,name+".png"),Buffer.from(r.data,"base64"))}
 async function size(width,height,mobile=false){await send("Emulation.setDeviceMetricsOverride",{width,height,deviceScaleFactor:1,mobile})}
 function assert(value,msg){if(!value)throw Error(msg)}
 await send("Runtime.enable");await send("Page.enable");await size(1280,900);await nav("index.html");
 await ready("document.querySelectorAll('.tag').length===6");await shot("desktop-six-signs");
 // Exercise the regular UI entry point across all three independent receivers.
 for(let generation=0;generation<3;generation++){
  await js("document.querySelector('[data-act=hide]').click()");await ready("document.querySelectorAll('button.cargo').length===12&&!document.querySelector('.tag')");
  for(let k=0;k<4;k++){
   await js("document.querySelector('button.cargo').click()");
   if(generation===0&&k===0){await shot("desktop-unlocked-choice");await nav("index.html");await ready("document.querySelector('[data-act=undo]')");await js("document.querySelector('[data-act=undo]').click()");await js("document.querySelector('button.cargo').click()")}
   await js("document.querySelector('[data-act=lock]').click()");await ready("document.querySelector('[data-act=file]')");
   if(generation===0&&k===0){await nav("index.html");await ready("document.querySelector('.receipt b')");await shot("desktop-locked-ticket")}
   await js("document.querySelector('[data-act=file]').click()");
  }
  await ready("document.querySelector('[data-act=next]')!==null");
  await js("document.querySelector('[data-act=next]').click()");
 }
 await ready("document.querySelectorAll('.manifest tr').length===13");await shot("desktop-archive");
 assert(await js("document.querySelectorAll('#stage details.own').length===3"),"archive missing receipts");
 await ready("document.getElementById('lab-event')!==null");
 await js("document.getElementById('lab-event').value=4;document.getElementById('lab-event').dispatchEvent(new Event('change',{bubbles:true}))");
 await js("document.getElementById('lab-add').selectedIndex=1;document.getElementById('lab-add').dispatchEvent(new Event('change',{bubbles:true}))");
 const chosen=await js("document.getElementById('lab-add').value");await nav("index.html");await ready("document.getElementById('lab-event')!==null");
 assert(await js("document.getElementById('lab-event').value==='4'")&&chosen===await js("document.getElementById('lab-add').value"),"archive experiment did not survive refresh");
 await js("document.getElementById('workshop').scrollIntoView()");await shot("desktop-swapped-inheritance");
 await js("sessionStorage.clear()");await size(390,844,true);await nav("index.html");await ready("document.querySelectorAll('.tag').length===6");await shot("mobile-six-signs");
 await js("document.querySelector('[data-act=hide]').click()");await shot("mobile-delivery");
 await js("document.querySelector('.cargo:last-child').scrollIntoView({block:'end'})");
 const mobileBoard=await js("(()=>{const q=document.querySelector('.spoken').getBoundingClientRect(),b=document.querySelector('.cargo:last-child').getBoundingClientRect();return {promptTop:q.top,promptBottom:q.bottom,lastBottom:b.bottom,viewport:innerHeight,policy:getComputedStyle(document.querySelector('.spoken')).position}})()");
 assert(mobileBoard.policy==='sticky'&&mobileBoard.promptTop>=-1&&mobileBoard.promptBottom<=mobileBoard.viewport+1&&mobileBoard.lastBottom<=mobileBoard.viewport+1,"spoken order unavailable near last cargo");
 await shot("mobile-last-cargo-with-order");
 assert(await js("document.documentElement.scrollWidth<=innerWidth+1"),"horizontal overflow on delivery");
 const sheets={};
 for(const portName of ["reed","mist"]){
  await size(1100,900);await nav("print/"+portName+".html");await ready("document.querySelectorAll('section.sheet').length===10");
  assert(await js("document.querySelectorAll('.piece svg').length===12&&document.querySelectorAll('.tag svg').length===6"),"print material incomplete");
  await shot(portName+"-print-preview");
  const r=await send("Page.printToPDF",{preferCSSPageSize:true,printBackground:false,displayHeaderFooter:false});
  const pdf=Buffer.from(r.data,"base64");const pages=(pdf.toString("latin1").match(/\/Type\s*\/Page\b/g)||[]).length;
  if(pages!==10)throw Error(portName+" prints "+pages+" pages (expected 10)");
  await writeFile(join(out,portName+".pdf"),pdf);sheets[portName]=pages;
 }
 assert(errors.length===0,"browser JS exceptions: "+JSON.stringify(errors));
 const result={browser:await send("Browser.getVersion"),workflow:"3 generations, 12 appearance choices, pending undo/reload, locked reload and hidden per-round scores; six unnumbered tags and 12 archive rows",paperPages:sheets,mobileBoard,desktop:[1280,900],mobile:[390,844],errors};
 await writeFile(join(out,"results.json"),JSON.stringify(result,null,2)+"\n");console.log(JSON.stringify(result));
}finally{ws?.close();proc.kill();for(let k=0;k<25&&proc.exitCode===null&&proc.signalCode===null;k++)await wait(80);await rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:100})}
