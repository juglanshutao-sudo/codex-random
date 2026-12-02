// Compare recovery against exhaustive placement on individual addresses, including holes.
const assert = require('node:assert/strict');
const path = require('node:path');
const Patch = require(path.resolve(process.argv[2], 'core.js'));
let seed=107814;
function random(n) {
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  return Math.floor(seed/4294967296*n);
}
function possible(used, lengths, width) {
  let active=new Set([used]);
  for (const len of lengths) {
    const next=new Set();
    for (const mask of active) {
      for(let p=0;p<=width-len;p++) {
        const range=((1<<len)-1)<<p;
        if(!(mask&range)) next.add(mask|range);
      }
    }
    active=next;
  }
  return active.size>0;
}
let solved=0, rescued=0, impossible=0;
for(let trial=0;trial<600;trial++) {
  const w=7+random(6), occupied=random(1<<w);
  const sizes=Array.from({length:2+random(4)},()=>1+random(4));
  const entries=[];
  function add(id,size,start,fixed=true,universe=1) {
    entries.push({id,kind:fixed?'reserve':'fixture',label:id,location:'Floor',universe,size,start,fixed});
  }
  for(let j=0;j<w;j++)if(occupied>>j&1) add('fixed-'+j,1,j+1);
  add('tail',512-w,w+1);
  // A separately occupied universe reuses U1 address 512 legally.
  add('other',1,512,true,2);
  for(let j=0;j<sizes.length;j++) add('cue-'+j,sizes[j],null,false);
  let expected=possible(occupied,sizes,w);
  let p={version:1,name:'Review',universes:2,entries};
  const frozen=JSON.stringify(p);
  let greedy=true, solution;
  try { Patch.propose(p); } catch {greedy=false;}
  try { solution=Patch.propose(p,true); }
  catch(err) { assert.match(err.message,/No arrangement fits/); }
  assert.equal(!!solution,expected,`trial ${trial}`);
  assert.equal(JSON.stringify(p),frozen);
  if(!expected) {impossible++; continue;}
  solved++; if(!greedy) rescued++;
  let mask=occupied;
  for(const e of solution.project.entries) {
    if(e.fixed) assert.deepEqual(e,entries.find(old=>old.id===e.id));
    else {
      assert.ok(e.start>=1 && e.start+e.size-1<=w);
      let bits=((1<<e.size)-1)<<(e.start-1);
      assert.equal(mask&bits,0);mask|=bits;
    }
  }
}
assert.ok(rescued>0);
console.log({cases:600,solved,rescued,impossible});
// Twelve odd free runs cannot fit these even jobs without a loss of one per run.
// The project's bounded search may certify infeasibility or explicitly reach its limit.
{
  const make=(id,size,start,fixed)=>({id,size,start,fixed,kind:fixed?'reserve':'fixture',label:id,location:'Floor',universe:1});
  const entries=[];
  for(let i=0;i<12;i++) entries.push(make('sep'+i,1,20*(i+1),true));
  entries.push(make('tail',272,241,true));
  for(let j=0;j<14;j++)entries.push(make('eight'+j,8,null,false));
  for(let j=0;j<14;j++)entries.push(make('six'+j,6,null,false));
  for(let j=0;j<8;j++)entries.push(make('four'+j,4,null,false));
  const p={version:1,name:'Parity',universes:1,entries};
  const before=JSON.stringify(p);let result;
  try { Patch.propose(p,true); } catch (err) {result=err.message;}
  assert.match(result,/Feasibility remains unknown|No arrangement fits/);
  assert.equal(before,JSON.stringify(p));
  console.log(result);
}
