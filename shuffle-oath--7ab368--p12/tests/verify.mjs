import assert from 'node:assert/strict'
import fs from 'node:fs'
import {check,trace,groups,counter} from '../engine.mjs'
const demo=check(JSON.parse(fs.readFileSync(new URL('../examples/salon.json',import.meta.url))))
assert.deepEqual(groups(demo).map(g=>g.ids),[[7,6,5],[8,9,4],[10,11,3],[2,0,1]])
assert.deepEqual(trace(demo,3).out,[7,6,5])
const counts={}
for(const k of [2,3,4]){
  const n=4*k, stats={legal:0,broken:0,liftFails:0,swapFails:0,offsetFails:0}
  if(k===4) stats.sampling='two runs plus alternating at every cut and split'
  for(let cut=0;cut<n;cut++)for(let dealt=0;dealt<=n;dealt++){
    function test(moves){
      const r={...demo,k,cut,dealt,moves}
      const {out}=trace(r)
      const keys=moves.split('').reduce((a,m,i)=>(a[m].push(out[i]),a),{L:[],R:[]})
      assert.deepEqual(keys.L,Array.from({length:dealt},(_,i)=>(cut+dealt-1-i)%n))
      assert.deepEqual(keys.R,Array.from({length:n-dealt},(_,i)=>(cut+dealt+i)%n))
      assert.equal(new Set(out).size,n)
      if(!groups(r).every(g=>g.good))stats.broken++
      for(const rule of ['lift','swap','offset'])if(groups(counter(r,rule)).some(g=>!g.good))stats[rule+'Fails']++
      stats.legal++
    }
    function walk(l,r,m){
      if(!l&&!r)return test(m)
      if(l)walk(l-1,r,m+'L')
      if(r)walk(l,r-1,m+'R')
    }
    if(k<4)walk(dealt,n-dealt,'')
    else {
      const alt=Array.from({length:Math.max(dealt,n-dealt)},(_,i)=>(i<dealt?'L':'')+(i<n-dealt?'R':'')).join('')
      for(const m of new Set(['L'.repeat(dealt)+'R'.repeat(n-dealt),'R'.repeat(n-dealt)+'L'.repeat(dealt),alt]))test(m)
    }
  }
  assert.equal(stats.broken,0)
  for(const v of ['liftFails','swapFails','offsetFails'])assert.ok(stats[v]>0&&stats[v]<stats.legal)
  counts[k]=stats
}
const failures=[null,{},[],{...demo,k:1},{...demo,cut:12},{...demo,dealt:1.5},{...demo,rule:'mystery'},{...demo,moves:'L'.repeat(12)},{...demo,moves:'LR'},{...demo,moves:'X'},{...demo,moves:null},{...demo,prediction:'maybe'}]
for(const f of failures)assert.throws(()=>check(f))
const alt={...demo,moves:'LLLLLRRRRRRR'}
assert.notDeepEqual(trace(alt).out,trace(demo).out)
console.log(JSON.stringify({counts,invalidRejected:failures.length,demoGroups:groups(demo),alternativeFirst:trace(alt).out.slice(0,3)},null,2))
