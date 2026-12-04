import vm from 'node:vm';
import fs from 'node:fs';
import assert from 'node:assert/strict';
import * as engine from '../engine.mjs';
import * as wild from '../wild.mjs';
import * as bells from '../bells.mjs';
const source=fs.readFileSync(new URL('../app.mjs',import.meta.url),'utf8').split('\n').slice(3).join('\n');
const KEY='bell-orchard.v1';
const disk=new Map();
let writeCount=0;
const localStorage={getItem:k=>disk.get(k)??null,setItem:(k,v)=>{writeCount++;disk.set(k,v)}};
const diskState=()=>JSON.parse(disk.get(KEY));
function tab(){
  function element(){return {style:{setProperty(){}},children:[],classList:{toggle(){}},querySelectorAll(){return[]},replaceChildren(){this.children=[]},append(c){this.children.push(c)},setAttribute(){},querySelector(){return {focus(){}}},showModal(){this.open=true},close(){this.open=false}}}
  const elements=new Map(), listeners={};
  const document={createElement:element,addEventListener(){},getElementById(k){if(!elements.has(k)) elements.set(k,element());return elements.get(k)}};
  const window={addEventListener(k,f){listeners[k]=f}};
  const ctx=vm.createContext({...engine,...wild,...bells,localStorage,document,window,clearTimeout,setTimeout});
  vm.runInContext(source,ctx,{filename:'app.mjs'});
  return {elements,key(k){listeners.keydown({key:k,preventDefault(){},target:{}})},place(t){elements.get('grid').onclick({target:{closest:()=>({dataset:{t}})}})},next(){elements.get('continue').children[0].onclick()},
    open(seed){elements.get('groves').onclick();document.getElementById('seed').value=String(seed);
      elements.get('wild-form').onsubmit({preventDefault(){}})},
    chooseGrove(level){elements.get('groves').onclick();elements.get('panel').onclick({target:{closest:()=>({dataset:{level}})}})}};
}
let a=tab(), b=tab();
a.place(0);a.key('2');a.place(3);
assert.deepEqual(diskState().wins[0],[0,-1,-1,1,-1,-1]);
a.next();
assert.equal(diskState().level,1);
assert.match(a.elements.get('chapter').textContent,/02 \/ 06/);
b.key('3');
assert.deepEqual(diskState().wins[0],[0,-1,-1,1,-1,-1]);
assert.equal(diskState().level,1);
assert.equal(diskState().selected,2);
let beforeBoot=writeCount;
let fresh=tab();
assert.equal(writeCount,beforeBoot);
assert.match(fresh.elements.get('chapter').textContent,/02 \/ 06/);
assert.equal(fresh.elements.get('continue').children.length,0);
console.log('GREEN: stale tab B changes only selection; a fresh tab resumes Grove 02 with the prior campaign win.');
disk.clear();
a=tab();a.place(0);a.key('2');a.place(3);a.next();
b=tab();b.key('3');
assert.deepEqual(diskState().wins[0],[0,-1,-1,1,-1,-1]);
assert.equal(diskState().level,1);
console.log('CONTROL: B opened after A progressed; same key leaves first win and Grove 02 intact.');


disk.clear();
a=tab();b=tab();
a.open(412);a.place(0);
const wild412=diskState().wildDrafts[412];
b.place(0);
assert.deepEqual(diskState().drafts[0],[0,-1,-1,-1,-1,-1]);
assert.deepEqual(diskState().wildDrafts[412],wild412);
assert.equal(diskState().mode,'wild');
b.open(413);b.place(0);
const wild413=diskState().wildDrafts[413];
a.place(3);
assert.equal(diskState().wild.seed,413);
assert.deepEqual(diskState().wildDrafts[413],wild413);
assert.equal(diskState().wildDrafts[412][3],0);
const play=tab();
assert.match(play.elements.get('chapter').textContent,/000413/);
play.open(412);play.key('2');
for(let i=0;i<diskState().wildDrafts[412].length;i++) {
  if(diskState().wildDrafts[412][i]===-1) {play.place(i);break;}
}
const changed=diskState().wildDrafts[412];
assert.notDeepEqual(changed,wild412);
play.key('u');
assert.equal(diskState().wildDrafts[412][3],0);
assert.deepEqual(diskState().wildDrafts[413],wild413);
console.log('GREEN: stale campaign/Wild writes preserve unrelated drafts, active seed and settings; undo persists only its reserve.');

const spec=wild.wildGrove(412);
const pattern=engine.solutions(spec.target)[0];
play.open(412);
for(const [i,id] of diskState().wildDrafts[412].entries()) {
  if(id!==-1){play.key(String(id+1));play.place(i);}
}
for(const [i,id] of pattern.entries()){
  if(id!==-1){play.key(String(id+1));play.place(i);}
}
assert.equal(play.elements.get('continue').children.length,1);
play.next();
assert.equal(diskState().wildDrafts[412],undefined);
assert.deepEqual(diskState().wild.slots,Array(spec.n).fill(-1));
assert.deepEqual(diskState().wildDrafts[413],wild413);
assert.equal(diskState().drafts[0][0],0);
assert.match(tab().elements.get('chapter').textContent,/000412/);
console.log('GREEN: explicit Replay this seed resets only its seed; other seed and campaign draft survive refresh.');
play.open(413);
a.open(412);
assert.deepEqual(diskState().wild.slots,Array(spec.n).fill(-1));
assert.deepEqual(diskState().wildDrafts[413],wild413);
console.log('GREEN: stale re-navigation after moving away cannot resurrect explicitly reset drafts.');
