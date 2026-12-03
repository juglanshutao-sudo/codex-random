const assert=require('node:assert/strict');
const S=require('../core'), mixer=require('../examples/mixer'), mixed=require('../examples/three-faults'), mega=require('../examples/mega-segment');
function oracle(p){
  // Independent per-hole flood fill from primitive manufacturing geometry.
  const map=new Map(),cut=new Set(p.cuts.map(String));
  for(const [y,a,b] of p.strips) for(let x=a;x<=b;x++)if(!cut.has(String([x,y])))map.set(String([x,y]),[]);
  function link(a,b,id){a=String(a);b=String(b);if(!map.has(a)||!map.has(b))return;map.get(a).push([b,id]);map.get(b).push([a,id]);}
  for(const [y,a,b] of p.strips)for(let x=a;x<b;x++)link([x,y],[x+1,y],'铜条');
  for(const w of p.wires)link(w.a,w.b,w.id);
  for(const [a,b] of p.traces)link(a,b,'原板走铜');
  const groups=new Map();for(const at of map.keys())if(!groups.has(at)){
    const queue=[at];groups.set(at,at);
    for(const cur of queue)for(const [n] of map.get(cur))if(!groups.has(n)){groups.set(n,at);queue.push(n);}
  }
  return {map,groups};
}
const cases=[];
function test(name,p,short,open){
 const out=S.analyze(p),{map,groups}=oracle(p),keys=[...groups.keys()];
 for(const a of keys)for(const b of keys)assert.equal(out.islands[a]===out.islands[b],groups.get(a)===groups.get(b));
 assert.equal(Object.keys(out.islands).length,keys.length);
 assert.equal(out.faults.filter(f=>f.kind==='short').length,short);assert.equal(out.faults.filter(f=>f.kind==='open').length,open);
 for(const f of out.faults)if(f.kind==='short'){
   assert.deepEqual(f.path[0].at,f.pins[0].at);assert.deepEqual(f.path.at(-1).at,f.pins[1].at);assert.notEqual(f.pins[0].net,f.pins[1].net);
   for(let i=1;i<f.path.length;i++)assert(map.get(String(f.path[i-1].at)).some(([n,v])=>n===String(f.path[i].at)&&v===f.path[i].via));
 }else{
   const reps=f.groups.map(g=>groups.get(String(g[0].at)));assert.equal(new Set(reps).size,reps.length);
   for(const g of f.groups)for(const pin of g)assert.equal(groups.get(String(pin.at)),groups.get(String(g[0].at)));
 }
 cases.push({name,holes:keys.length,compared:keys.length**2,conductors:out.conductors,faults:out.faults});
}
test('原创混音器',mixer,0,0);
test('移除 B09 切口',{...mixer,cuts:mixer.cuts.slice(1)},1,0);
test('移除 W1',{...mixer,wires:mixer.wires.slice(1)},0,1);
test('去两切口并添 W4',mixed,3,0);
assert(S.analyze(mixed).faults.some(f=>new Set(f.path.map(n=>n.via).filter(x=>/^W/.test(x))).size>=3));
const cross={...mixer,name:'跨线反例',cuts:[],parts:[],wires:[{id:'W1',a:[0,0],b:[4,4]},{id:'W2',a:[0,4],b:[4,0]}],cols:5,rows:5,strips:[[0,0,0],[0,4,4],[4,0,0],[4,4,4]],refs:[[0,0],[4,4]]};
test('X 形绝缘跨线交叉',cross,0,0);
assert.notEqual(S.analyze(cross).islands['0,0'],S.analyze(cross).islands['0,4']);
test('MIT 实板四条扇出',mega,0,0);assert.equal(mega.traces.length,4);assert.equal(mega.strips.length,9);
assert.throws(()=>S.validate({...mixer,cuts:[[3,1]]}),/未切铜/);
assert.throws(()=>S.validate({...mixer,wires:[{id:'Z',a:[3,1],b:[5,5]}]}),/占用/);
console.log(JSON.stringify({date:'2026-12-02',cases,invalid:['切孔占脚','重占端孔']},null,2));
