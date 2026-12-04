const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const js=(n)=>fs.readFileSync(require('path').join(__dirname,'..',n),'utf8'), engine=require('../engine');
const key="emberline.reserve.v1";
const freshStore=()=>({map:new Map(),events:[]});
const boot=(id,{map,events})=>{
 const ctxProxy=new Proxy({}, {get:(_,k)=>function(){return ctxProxy},set:()=>true});
 let roots={};
 function element(tag){
   let node={tag,children:[],dataset:{},checked:true,focus(){},setAttribute(){},showModal(){this.open=true;},close(){this.open=false;},replaceChildren(){this.children=[];},append(...c){this.children.push(...c);},getContext(){return ctxProxy}};
   Object.defineProperty(node,'innerHTML',{get(){return this.html||''},set(html){this.html=html;this.children=[];for(const m of html.matchAll(/<button[^>]*(?:id="([^"]+)"|data-(open|best|last)="([^"]+)")[^>]*>/g)){let b=element('button');if(m[1]){roots[m[1]]=b;b.id=m[1]}if(m[2])b.dataset[m[2]]=m[3];this.children.push(b);}}});
   node.querySelectorAll=sel=>node.children.filter(x=>Object.hasOwn(x.dataset,sel.slice(6,-1)));
   return node;
 }
 for(const n of 'columns rows legend title reserve mission grid forecast control mode turn note campaign dialog dialogTitle dialogBody guide journal close'.split(' '))roots[n]=element('div');
 const document={getElementById:id=>roots[id]??null,createElement:element,createTextNode:s=>s};
 const localStorage={getItem:k=>map.get(k)??null,setItem:(k,v)=>{map.set(k,v);events.push([id,k,v])}};
 let vmContext=vm.createContext({document,localStorage});for(const f of ['engine.js','tiles.js','app.js'])vm.runInContext(js(f),vmContext,{filename:f});
 return {click:id=>roots[id].onclick(), at:c=>roots.grid.children.find(b=>b.dataset.square===c).onclick(), buttons:k=>roots.dialogBody.querySelectorAll('[data-'+k+']'), title:()=>roots.title.textContent, count:()=>roots.campaign.textContent};
};
const path=['B5','C3',null,null]; const r=engine.result(engine.levels[0],engine.replay(engine.levels[0],path));assert.deepEqual([r.won,r.score],[true,325]);
const win=tab=>{for(const c of path){if(c)tab.at(c);tab.click('advance')}};
const openAlder=tab=>{tab.click('journal');tab.buttons('open').find(b=>b.dataset.open==='0').onclick()};
let q=freshStore(),a=boot('A',q),b=boot('B',q);win(a);assert.deepEqual(JSON.parse(q.map.get(key)).best.alder,path);assert.equal(a.count(),'1 / 3 reserves held');openAlder(b);let c=boot('C',q);assert.equal(c.count(),'1 / 3 reserves held');assert.deepEqual(JSON.parse(q.map.get(key)).best.alder,path);assert.deepEqual(JSON.parse(q.map.get(key)).last.alder,path);assert.deepEqual(JSON.parse(q.map.get(key)).runs.alder,path);assert.deepEqual(q.events.map(e=>e[0]),['A','A','A','A','B']);
console.log('GREEN preopened B only opens existing patrol; A saved victory 325; new C',c.count(),q.map.get(key));
q=freshStore();a=boot('A',q);win(a);b=boot('B after',q);openAlder(b);assert.equal(boot('C',q).count(),'1 / 3 reserves held');console.log('CONTROL B opened after A win preserves progress',q.map.get(key));
q=freshStore();a=boot('A',q);win(a);const before=q.map.get(key);b=boot('B after',q);b.click('watch');b.click('beginTrial');b.click('advance');b.click('endTrial');b.click('exitReplay');assert.equal(q.map.get(key),before);assert.equal(q.events.length,4);console.log('CONTROL read-only trial preserved storage bytes');


q=freshStore();a=boot('A',q);win(a);const open=tab=>{tab.click('journal');tab.buttons('open').find(x=>x.dataset.open==='1').onclick()};b=boot('B',q);
a.click('journal');a.click('reset');a.click('confirm');a.at('B5');a.click('advance');
open(b);b.click('advance');c=boot('C',q);
const rr=JSON.parse(q.map.get(key));
assert.equal(c.title(),engine.levels[1].name);assert.equal(c.count(),'1 / 3 reserves held');assert.deepEqual(rr.last.alder,path);assert.deepEqual(rr.best.alder,path);assert.deepEqual(rr.runs.alder,['B5']);assert.equal(Object.values(rr.runs).length,2);
console.log('GREEN unrelated reserve and confirmed restart preserve all other current records',q.map.get(key));
q=freshStore();q.map.set(key,'broken json');a=boot('A',q);win(a);
assert.equal(boot('C',q).count(),'1 / 3 reserves held');console.log('GREEN corrupt but writable storage can recover with a new patrol');
