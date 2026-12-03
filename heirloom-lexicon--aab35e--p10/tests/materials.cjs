"use strict";
const fs=require("node:fs");
const path=require("node:path");
function verifyMaterials(files){
const G=new Function(files['game.js']+'return Ferry;')(),log=[];
function need(v,mark){if(!v)throw Error(mark);log.push(mark)}
for(const fn of ['print/reed.html','print/mist.html']){
 const html=files[fn];const pages=[...html.matchAll(/<section class="sheet" data-page="(\d+)">([\s\S]*?)<\/section>/g)].map(m=>m[2]);
 need(pages.length===10,fn+' · ten material pages');need((pages[0].match(/class="box piece"/g)||[]).length===12,fn+' · twelve cargo');
 const patterns=[...pages[0].matchAll(/<svg[\s\S]*?<\/svg>/g)].map(m=>m[0].replace(/aria-label="[^"]*"/,''));
 need(new Set(patterns).size===12,fn+' · twelve distinct printed illustrations');
 const tags=[...pages[1].matchAll(/class="box tag"><b>([A-L])<\/b>[\s\S]*?<strong>([^<]+)<\/strong>/g)].map(m=>({id:m[1].charCodeAt(0)-65,word:m[2]}));
 need(tags.length===6&&new Set(tags.map(t=>t.id)).size===6,fn+' · six initial labels');
 const publicOrders=[...pages[1].matchAll(/class="box letter"><small>口信 \d<\/small><strong>([^<]+)<\/strong>/g)].map(m=>m[1]);
 const answers=[...pages[8].matchAll(/<tr><td>\d<\/td><td>([^<]+)<\/td><td>([A-L])<\/td><td>(已见|未见)<\/td><\/tr>/g)].map(m=>({word:m[1],id:m[2],seen:m[3]}));
 const ledger=new Map();for(const m of pages[8].matchAll(/<tr><td>([A-L])<\/td><td>([^<]+)<\/td><td>([A-L])<\/td><td>([^<]+)<\/td><\/tr>/g)){ledger.set(m[1],m[2]);ledger.set(m[3],m[4])}
 need(ledger.size===12&&tags.every(t=>ledger.get(G.code(t.id))===t.word),fn+' · starter tags match private manifest');
 need(answers.length===4&&publicOrders.length===4&&answers.every((a,i)=>a.word===publicOrders[i]&&ledger.get(a.id)===a.word&&(tags.some(t=>G.code(t.id)===a.id)?'已见':'未见')===a.seen),fn+' · slips agree with sealed key');
 need(answers.filter(a=>a.seen==='已见').length===2&&!publicOrders.some(w=>/[^a-z-]/.test(w)),fn+' · 2+2, no answers or classification printed on slips');
 need([5,6,7].every(i=>(pages[i].match(/class="box tagblank"/g)||[]).length===6&&pages[i].includes('class="band"')),fn+' · 3 wrappers, 18 writable labels');
}
const el=()=>({value:'',innerHTML:'',textContent:'',addEventListener(e,fn){this[e]=fn},focus(){},reportValidity(){return true}});
const ids=Object.fromEntries(['#stage','#notice','#port','#mode','#seed','#config'].map(k=>[k,el()]));
ids['#port'].value="0";ids['#mode'].value="weave";ids['#seed'].value="41";
const doc={querySelector:s=>ids[s],body:{},activeElement:null};new Function('document',files['game.js']+'\n'+files['art.js']+'\n'+files['table.js'])(doc);
const st=ids['#stage'];const click=(kind,value)=>st.click({target:{closest(){return {dataset:{[kind]:value},hasAttribute:k=>k==='data-id'&&kind==='id'}}}});
for(let k=0;k<3;k++){
 need((st.innerHTML.match(/class="tag"/g)||[]).length===6,'generation '+k+' has six visible labels');click("act","hide");
 for(let t=0;t<4;t++){need((st.innerHTML.match(/class="cargo"/g)||[]).length===12&&!st.innerHTML.includes('class="tag"')&&!st.innerHTML.includes('开封词谱'),'generation '+k+' concealed delivery '+t);click("id","0")}
 need(st.innerHTML.includes('本代回执'),'generation '+k+' score receipt');click("act","next");
}
need(st.innerHTML.includes('开封词谱')&&(st.innerHTML.match(/<details>/g)||[]).length===3,'archive with three receipts');need(st.innerHTML.includes('你在本机的指认')&&(st.innerHTML.match(/<small>← /g)||[]).length===36,'36 provenance entries');
ids["#port"].value="1";ids["#port"].change();need(ids["#seed"].value==='73'&&st.innerHTML.includes('雾屿'),'switch port resets seed and archive');click("act","reveal");need(st.innerHTML.includes('模拟归档')&&!st.innerHTML.includes('你在本机的指认'),'simulation and own practice separated');
return {checks:log.length,passed:log};
}
const keys=["game.js","art.js","table.js","print/reed.html","print/mist.html"];
const files=Object.fromEntries(keys.map(k=>[k,fs.readFileSync(path.join(__dirname,"..",k),"utf8")]));
console.log(JSON.stringify(verifyMaterials(files),null,2));
