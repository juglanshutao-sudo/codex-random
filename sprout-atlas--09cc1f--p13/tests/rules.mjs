import assert from 'node:assert/strict'
import {initial,play,prepare,topology} from '../engine.mjs'
import {samples} from '../samples.mjs'
const p=(s,a,b,path,fraction=.5)=>play(s,{from:a,to:b,path,fraction})
const seeds=[[0,0],[50,50],[52,52],[127,61]]
let s=initial(seeds)
const outer=[[0,0],[100,0],[100,100],[0,100],[0,0]]
s=p(s,0,0,outer,.25)
let t=topology(s)
assert.equal(t.faces.length,2)
assert.deepEqual([...t.faces[1].nodes].sort(),[0,1,2,4])
assert.deepEqual([...t.faces[0].nodes].sort(),[0,3,4])
assert.throws(()=>prepare(s,1,3,[[50,50],[127,61]]),/旧线/)
assert.throws(()=>prepare(s,3,4,[[127,61],[100,63],[125,13],[100,0]]),/旧线/)
assert.doesNotThrow(()=>prepare(s,3,4,[[127,61],[100.01,63],[125,13],[100,0]]))
assert.throws(()=>prepare(s,0,4,[[0,0],[100,0]]),/旧线/)
assert.throws(()=>prepare(s,0,0,outer),/余枝/)
assert.throws(()=>prepare(s,1,2,[[50,50],[68,68],[52,52]]),/自身/)
s=p(s,1,1,[[50,50],[60,50],[60,60],[50,60],[50,50]],.25)
t=topology(s)
assert.equal(t.faces.length,3)
assert.deepEqual(t.faces.map(f=>[...f.nodes].sort()).sort((a,b)=>a.length-b.length).map(a=>a.join('')).sort(),['0145','034','125'].sort())
assert.equal(t.lives,10)
assert.throws(()=>prepare(initial([[0,0],[10,10],[5,5]]),0,1,[[0,0],[10,10]]),/第三/)
assert.throws(()=>prepare(initial([[0,0]]),0,0,[[0,0],[10,10],[10,0],[0,10],[0,0]]),/自身/)
const one=initial([[0,0]])
const first=p(one,0,0,[[0,0],[10,0],[10,10],[0,10],[0,0]],.5)
const final=p(first,0,1,[[0,0],[10,10]])
assert.equal(topology(first).canMove,true)
assert.equal(topology(final).canMove,false)
assert.equal(topology(final).lives,1)
assert.equal(final.moves.length,3*one.nodes.length-1)
// A genuine terminal with two unused tips in separated faces of one loop.
// Its seed A spent two ends on its own loop; each side then closes one tip.
let splitGame=initial([[0,0],[24,14]])
splitGame=p(splitGame,0,0,[[0,0],[50,0],[50,50],[0,50],[0,0]],.25)
splitGame=p(splitGame,1,1,[[24,14],[30,14],[30,20],[24,20],[24,14]],.25)
splitGame=p(splitGame,0,2,[[0,0],[-10,-10],[50,-10],[50,0]])
splitGame=p(splitGame,1,3,[[24,14],[27,10],[30,14]])
assert.equal(topology(splitGame).lives,2)
assert.equal(topology(splitGame).canMove,false)
for(const board of Object.values(samples)){
  let v=initial(board.seeds)
  for(const move of board.moves){
    const old=topology(v)
    v=play(v,move)
    const q=topology(v)
    assert.equal(q.lives,old.lives-1)
    assert.ok(v.nodes.every(n=>n.degree<=3))
    assert.ok(v.moves.length<=3*board.seeds.length-1)
  }
}
console.log('PASS · self-loop, shared endpoints, crossing/touch/overlap, near-miss, third seed, nested faces + isolated seeds, distinct-face terminal, 3n−1 finish, all three sample scores')
// The stored old-edge order is the reverse of its physical order along the
// stroke. The marker and retained segment must follow drawing direction.
const walls=initial([[0,0],[100,0],[75,-10],[75,10],[25,-10],[25,10]])
for(const [from,to] of [[2,3],[4,5]]){
  walls.edges.push({from,to,path:[walls.nodes[from].p,walls.nodes[to].p]})
  walls.nodes[from].degree=walls.nodes[to].degree=1
}
assert.throws(()=>prepare(walls,0,1,[[0,0],[10,0],[100,0]]),e=>{
  assert.deepEqual(e.collision.point,[25,0]);assert.equal(e.collision.segment,1)
  assert.deepEqual(e.path.slice(0,e.collision.segment+1),[[0,0],[10,0]])
  return true
})
assert.throws(()=>prepare(walls,1,0,[[100,0],[0,0]]),e=>{
  assert.deepEqual(e.collision.point,[75,0]);return true
})
const third=initial([[0,0],[20,20],[8,8]])
assert.throws(()=>prepare(third,0,1,[[0,0],[20,20]]),e=>{
  assert.deepEqual(e.collision.point,[8,8]);return true
})
console.log('PASS · first-contact coordinates in both travel directions, third-seed location and safe segment boundary')
