"use strict";
const fs=require("node:fs"),path=require("node:path");
function assess(f){
const G=new Function(f['game.js']+'return Ferry;')();const A=new Function(f['game.js']+f['art.js']+'return FerryArt;')();
const V=new Function(f['game.js']+f['voyage.js']+'return Voyage;')();const checks=[];function ok(b,s){if(!b)throw Error(s);checks.push(s)}
function rig(store){
 const el=()=>({value:"",innerHTML:"",textContent:"",dataset:{},addEventListener(name,fn){this[name]=fn},focus(){},reportValidity(){return true}});
 const els=Object.fromEntries(["#stage","#notice","#port","#mode","#seed","#config"].map(k=>[k,el()]));els["#port"].value="0";els["#seed"].value="41";els["#mode"].value="weave";
 const doc={querySelector:k=>els[k],body:{},activeElement:null};const session={getItem:k=>store[k]??null,setItem:(k,v)=>store[k]=v};
 new Function('document','location','sessionStorage',f['game.js']+f['art.js']+f['voyage.js']+f['workshop.js']+f['table.js'])(doc,{pathname:'/ferry/index.html'},session);
 const stage=els["#stage"],click=(name,val)=>stage.click({target:{closest:()=>({dataset:{[name]:String(val)},hasAttribute:k=>k==='data-'+name})}});
 return {els,stage,act:v=>click('act',v),pick:v=>click('slot',v)};
}
for(const [p,fn] of ['print/reed.html','print/mist.html'].entries()){
 const pages=[...f[fn].matchAll(/<section class="sheet" data-page="(\d+)">([\s\S]*?)<\/section>/g)].map(m=>m[2]);
 ok(pages.length===10,fn+' 10 sheets');const pieces=[...pages[0].matchAll(/class="box piece">(<svg[\s\S]*?<\/svg>)<div class="codefold">折入 · ([A-L])<\/div>/g)];
 ok(pieces.length===12&&pieces.every(m=>m[1].includes(A.describe(p,m[2].charCodeAt(0)-65))),fn+' 12 illustrations with correct fold-in IDs');
 ok(!pages[0].includes('piece"><b>')&&!pages[1].includes('tag"><b>'),fn+' no face IDs outside fold');
 const tags=[...pages[1].matchAll(/class="box tag"><svg[^>]*aria-label="([^"]*)"[\s\S]*?<strong>([^<]+)<\/strong>/g)].map(m=>({id:G.all.find(id=>A.describe(p,id)===m[1]),word:m[2]}));
 ok(tags.length===6&&new Set(tags.map(t=>t.id)).size===6,fn+' six learnable pictures, unnumbered');
 const map=new Map();for(const m of pages[8].matchAll(/<tr><td>([A-L])<\/td><td>([^<]+)<\/td><td>([A-L])<\/td><td>([^<]+)<\/td><\/tr>/g)){map.set(m[1],m[2]);map.set(m[3],m[4])}
 const letters=[...pages[1].matchAll(/class="box letter"><small>口信 \d<\/small><strong>([^<]+)<\/strong>/g)].map(m=>m[1]);
 const key=[...pages[8].matchAll(/<tr><td>\d<\/td><td>([^<]+)<\/td><td>([A-L])<\/td><td>(已见|未见)<\/td><\/tr>/g)];
 ok(map.size===12&&tags.every(t=>map.get(G.code(t.id))===t.word),fn+' concealed founder lookup agrees');
 ok(key.length===4&&letters.length===4&&key.every((m,i)=>m[1]===letters[i]&&m[1]===map.get(m[2])&&(tags.some(t=>G.code(t.id)===m[2])?'已见':'未见')===m[3]),fn+' same 2/2 sealed order key');
 for(const page of [5,6,7]){const tags=[...pages[page].matchAll(/class="box tagblank"><svg[^>]*aria-label="([^"]*)"/g)].map(m=>m[1]);ok(tags.length===12&&new Set(tags).size===12&&!pages[page].includes('货号 ______'),fn+' generation '+(page-4)+' can hand off any six unnumbered pictures')}
 const saved={};let browser=rig(saved);const keyName=Object.keys(saved)[0],state=()=>JSON.parse(saved[keyName]);const wordsOnly=[];
 browser.els['#port'].value=String(p);browser.els['#mode'].value='drift';browser.els['#seed'].value='24680';browser.els['#config'].submit({preventDefault(){}});
 const game=G.simulate(p,'drift',24680);
 for(let g=0;g<3;g++){
  const learned=browser.stage.innerHTML;ok(!/class="serial"|data-id=|>\s*[A-L]\s*</.test(learned),'p'+p+' g'+g+' no letter in learning');
  browser.act('hide');const layoutTrace=[];
  for(let t=0;t<4;t++){
   const html=browser.stage.innerHTML;ok(!/class="serial"|data-id=|>\s*[A-L]\s*<|aria-label="选择 [A-L]/.test(html),'p'+p+' g'+g+' t'+t+' no answer ID in rendered choices/accessible labels');
   const slots=[...html.matchAll(/data-slot="(\d+)" aria-label="选择([^"]+)"/g)];ok(slots.length===12&&new Set(slots.map(s=>s[2])).size===12,'p'+p+' g'+g+' t'+t+' all 12 distinct accessible pictures');layoutTrace.push(slots.map(x=>x[2]).join('|'));
   const target=game.rounds[g].orders[t].id;const slot=Number(slots.find(m=>m[2]===A.describe(p,target))[1]);browser.pick(slot);
   if(t===0){const prev=browser.stage.innerHTML;ok(!/>\s*[A-L]\s*</.test(prev),'preview has no archive ID');browser=rig(saved);ok(browser.stage.innerHTML===prev&&state().picks[g].length===0,'reload pending choice without revealing code');browser.act('undo');ok(state().phase==='guess'&&state().pending===null,'undo before commitment');browser.pick(slot)}
   browser.act('lock');ok(state().picks[g][t]===target&&browser.stage.innerHTML.includes('<b>'+G.code(target)+'</b>')&&!browser.stage.innerHTML.includes('class="outcomes"'),'locked ticket reveals chosen code only');
   const ticket=browser.stage.innerHTML;browser=rig(saved);ok(ticket===browser.stage.innerHTML,'reload locked receipt');browser.act('undo');browser.act('lock');ok(state().picks[g].length===t+1,'no rollback or double credit after reveal');browser.act('file');
  }
  ok(new Set(layoutTrace).size===4,'four distinct candidate layouts');ok(!browser.stage.innerHTML.includes('class="outcomes"'),'tally sealed until final');browser.act('next');
 }
 ok(state().phase==='report'&&browser.stage.innerHTML.includes('你在本机的指认')&&browser.stage.innerHTML.includes('class="manifest"'),'archive opens only at end of practice');
 ok(state().picks.every((row,i)=>G.score(game.rounds[i].orders,row).seen===2&&G.score(game.rounds[i].orders,row).unseen===2),'all ledger IDs match selected appearances');
 saved[keyName]='{"v":2,"gen":999}';browser=rig(saved);ok(state().phase==="learn"&&V.valid(state()),'corrupt session resets safely');
}
return {checks:checks.length,passed:checks};
}
const keys=["game.js","art.js","voyage.js","workshop.js","table.js","print/reed.html","print/mist.html"];
const files=Object.fromEntries(keys.map(k=>[k,fs.readFileSync(path.join(__dirname,"..",k),"utf8")]));
console.log(JSON.stringify(assess(files),null,2));
