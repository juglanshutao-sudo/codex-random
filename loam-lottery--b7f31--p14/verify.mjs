import assert from 'node:assert/strict'
import {CAP,CROPS,FINAL_RESERVE,RATIONS,TARGET,climate,harvestFor,replay,settle,sow,start,sum} from './engine.mjs'
import {play} from './strategy.mjs'
for(const bad of [-1,1.2,2**32,NaN])assert.throws(()=>start(bad))
assert.equal(start(2**32-1).seed,4294967295)
const g=start(3),snapshot=JSON.stringify(g)
assert.throws(()=>sow(g,['rye','bad','rye']))
assert.throws(()=>sow({...g,stock:1},['rye','rye','rye']))
const stored=sow(g,['rye','bean','bean'])
assert.equal(JSON.stringify(g),snapshot)
assert.equal(stored.phase,'store')
for(const n of [-1,0.5,stored.stock+1])assert.throws(()=>settle(stored,n))
assert.equal(settle(stored,0).stock,CAP)
assert.equal(settle(stored,0).history[0].spoiled,stored.stock-CAP)
assert.throws(()=>sow(stored,['rye','bean','bean']))
assert.equal(harvestFor({soil:3,last:'bean'},'rye',1),12)
assert.equal(harvestFor({soil:3,last:'rye'},'rye',1),7)
assert.deepEqual(stored.fields.map(f=>f.soil),[2,5,7])
assert.equal(climate(3,0).odds.reduce((a,b)=>a+b),100)
const sample=play(3)
assert.equal(sample.game.phase,'won')
assert.equal(sample.game.pledge,64)
assert.deepEqual(replay(3,sample.moves),sample.game)
const beforeLast=replay(3,sample.moves.slice(0,-1))
const last=sow(beforeLast,sample.moves.at(-1).picks)
assert.equal(settle(last,last.stock-4).phase,'missed')
assert.equal(settle(last,last.stock-5).phase,'won')
assert.equal(settle({...last,pledge:TARGET-(last.stock-5)-1},last.stock-5).phase,'missed')
assert.equal(settle({...last,pledge:TARGET-(last.stock-5)},last.stock-5).phase,'won')
assert.equal(settle({...last,stock:5,pledge:TARGET},0).stock,FINAL_RESERVE)
const hunger=sow({...g,stock:0},['fallow','fallow','fallow'])
assert.equal(hunger.phase,'shortage')
assert.equal(hunger.history[0].balance,-9)
const ends={}
for(let seed=1;seed<=100;seed++)for(const style of ['outlook','blind','rye']){
  const {game,moves}=play(seed,style)
  ends[game.phase]=(ends[game.phase]||0)+1
  assert.deepEqual(replay(seed,moves),game)
  for(const [i,r] of game.history.entries()){
    assert.equal(r.opening-r.cost+sum(r.harvest)-RATIONS[i],r.balance)
    assert.equal(r.shipped+r.kept+r.spoiled,Math.max(0,r.balance))
    assert(r.kept>=0&&r.kept<=CAP)
    r.fields.forEach(f=>assert(f.soil>=0&&f.soil<=8&&Object.hasOwn(CROPS,f.last)))
  }
}
assert.deepEqual(ends,{shortage:131,won:118,missed:51})
console.log('300 complete strategy games and exact replay checks passed.',ends)
console.log('Verified soil, seed limits, storage overflow, ration deficit and both final thresholds.')
