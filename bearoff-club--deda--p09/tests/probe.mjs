import assert from 'node:assert/strict'
import {routes,expanded,best,play,count} from '../engine.mjs'
for(const [board,dice,length,first] of [
  [[0,1,0,0,0,0],[2,6],1,6], [[0,0,0,1,0,0],[4,2],2,2],
  [[0,0,0,4,0,0],expanded([4,4]),4,4], [[0,0,0,0,1,1],[2,6],2,null]
]){
  const result=routes(board,dice)
  assert(result.every(p=>p.length===length && (!first || p[0].die===first)))
  console.log(JSON.stringify({board,dice,paths:result.length,sample:result[0]}))
}
assert(routes([0,1,0,1,0,0],[3])[0][0].from===4)
for(let seed=0;seed<80;seed++) {
  let b=[2,1,0,2,1,3], turn=0
  while(count(b) && turn<40){
    const a=(seed+turn*5)%6+1, d=(seed+turn*3+1)%6+1
    b=best(b,expanded([a,d])).reduce(play,b); turn++
    assert(b.every(n=>n>=0))
  }
  assert(!count(b))
}
console.log('80 deterministic endgames finished')
