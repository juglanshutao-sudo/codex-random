const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const dir = path.resolve(process.argv[2] ?? path.join(__dirname, '..'));
const source = ['logic.js','puzzles.js','game.js'].map(f => [f, fs.readFileSync(path.join(dir,f),'utf8')]);
const puzzles = require(path.join(dir,'puzzles.js'));
const key = 'lantern-press.play.v1';
const store = new Map();
const get = () => JSON.parse(store.get(key));

function element() {
  const classes = new Set();
  const node = {
    children:[], dataset:{}, events:{}, open:false, clientWidth:600, style:{setProperty(){}},
    set className(v) { classes.clear(); v.split(/ +/).forEach(x=>classes.add(x)); },
    classList:{add:k=>classes.add(k),remove:k=>classes.delete(k),toggle(k,v){ v?classes.add(k):classes.delete(k); }},
    setAttribute(){}, focus(){}, close(){this.open=false;}, showModal(){this.open=true;}, setPointerCapture(){},
    addEventListener(k, fn){this.events[k]=fn;}, append(x){this.children.push(x);}, replaceChildren(){this.children=[];},
    matches(s){return s.split('.').slice(1).every(x=>classes.has(x));},
    querySelectorAll(s){ return this.children.filter(x=>x.matches(s)); },
    querySelector(s){ const id=s.match(/data-id="(\d+)"/)?.[1];return this.children.find(x=>String(x.dataset.id)===id); }
  };
  return node;
}

function makeTab(denied=false) {
  const roots=new Map(), events={};
  const at = s => {
    if(!roots.has(s)) roots.set(s,element());
    return roots.get(s);
  };
  const tools=[0,1,2].map(x=>Object.assign(element(),{dataset:{tool:x}}));
  const doc={
    querySelector:at, querySelectorAll:s=>s==='[data-tool]'?tools:[],
    createElement:element, addEventListener:(k,fn)=>{events[k]=fn;}
  };
  const context=vm.createContext({
    window:{innerWidth:1280,addEventListener(){}},document:doc,localStorage:{
      getItem:k=>{if(denied)throw new Error('denied');return store.get(k)??null;},
      setItem:(k,v)=>{if(denied)throw new Error('denied');store.set(k,v);}
    }
  });
  for(const [f,s] of source) vm.runInContext(s, context, {filename:f});
  const board=at('#board');
  const cell=i=>board.querySelector('[data-id="'+i+'"]');
  const keypress=(key,extra={})=>events.keydown({key,preventDefault(){},...extra});
  return {
    key:keypress,
    tapTool:i=>tools[i].onclick(),
    paint:(i)=>board.events.keydown({key:' ',target:cell(i),preventDefault(){}}),
    value:i=>Number(cell(i).dataset.v),
    undo:()=>keypress('z',{ctrlKey:true}),
    album:()=>at('#album-count').textContent,
    status:()=>at('#save-state').innerHTML,
    victory:()=>at('#sheet').open,
    close:()=>at('#close').onclick(),
    jump(i, collection=false) {
      const btn={dataset:{go:i},hasAttribute:k=>k==='data-go',closest:()=>collection?{}:null};
      events.click({target:{closest:()=>btn}});
    },
    choice(action,i) {
      const btn={dataset:{action,index:i},hasAttribute:()=>false};
      events.click({target:{closest:()=>btn}});
    }
  };
}
function solve(tab, plate) {
  const p=puzzles[plate];
  for(const ink of [1,2]){
    tab.key(String(ink));
    p.rows.join('').split('').forEach((v,i) => {if(Number(v)===ink && tab.value(i)!==ink) tab.paint(i)});
  }
}

store.clear();
let a=makeTab(), b=makeTab();
a.paint(1);
assert.equal(get().records[0].board[1],1);
assert.equal(get().records[0].history.length,1);
b.key('2'); 
let c=makeTab();
assert.equal(get().tool,2);
assert.equal(c.value(1),1,'stale key 2 erased recent paint on fresh reload');
assert.equal(get().records[0].history.length,1);
c.undo();
assert.equal(c.value(1),-1);
assert.equal(makeTab().value(1),-1);
console.log('PASS stale key 2 preserves board and undo; selection persists; normal Ctrl-Z and reload');

store.clear();
a=makeTab(); b=makeTab(); solve(a,0);
assert.equal(a.album(),'1/4'); assert.ok(a.victory());
a.jump(1);
assert.equal(get().active,1);
const complete=get().records[0];
b.tapTool(0);
c=makeTab();
assert.equal(get().active,1);
assert.equal(get().tool,0);
assert.equal(c.album(),'1/4');
assert.deepEqual(get().records[0],complete);
console.log('PASS stale click preserves full album, all 17 undo entries and unlocked next plate');

// Intentional edits on one plate must not reset resources belonging to another plate.
a.key('2'); a.paint(3);
const freshSecond=get().records[1];
b.key('1'); b.paint(2);
assert.equal(get().active,1);
assert.equal(get().records[0].collected,true);
assert.deepEqual(get().records[1],freshSecond);
c=makeTab(); c.jump(0,true); c.choice('replay',0); c.choice('reset',0);
assert.equal(get().active,0);
assert.equal(get().records[0].board.filter(n=>n===-1).length,23);
assert.equal(get().records[0].history.length,0);
assert.equal(get().records[0].collected,true);
assert.deepEqual(get().records[1],freshSecond);
assert.equal(makeTab().album(),'1/4');
console.log('PASS unrelated plate edits and deliberate reset retain other board and collected flag');

store.clear();
store.set(key,'broken JSON');
c=makeTab(); c.paint(1);
assert.equal(makeTab().value(1),1);
c=makeTab(true); c.paint(2);
assert.equal(c.value(2),1);
assert.equal(c.status(),'本次暂存');
assert.equal(get().records[0].board[2],-1);
console.log('PASS corrupt storage recovery and unavailable storage truthfully signals session-only play');
