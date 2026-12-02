// Differential test: independent bottom-up Bellman table, using all 36 ordered
// dice outcomes. Compare the original heuristic and the UI's actual selector.
import assert from 'node:assert/strict'
import {best,count,expanded,merit,pips,play,routes} from '../engine.mjs'
import {strategy,expectedRolls} from '../strategy.mjs'
const positions=new Map([['0,0,0,0,0,0',[0,0,0,0,0,0]]])
for(let pieces=1;pieces<=3;pieces++){
  for(const b of [...positions.values()].filter(b=>count(b)===pieces-1)) for(let i=0;i<6;i++){
    const next=b.slice();next[i]++;positions.set(next.join(','),next)
  }
}
const table=new Map([['0,0,0,0,0,0',0]])
const value=b=>table.get(b.join(','))
let correctedErrors=0, correctedLoss=0, nonterminalExample=null
let cases=0,maxLoss=0,example=null,v1Errors=0,v3Errors=0,loss=0
for(const board of [...positions.values()].filter(count).sort((a,b)=>pips(a)-pips(b))){
  let total=0
  for(let a=1;a<=6;a++) for(let b=1;b<=6;b++){
    const dice=expanded([a,b])
    const optimal=Math.min(...routes(board,dice).map(path=>value(path.reduce(play,board))))
    // In V1, slice(0,-1) counted five empty points even on a finished board.
    const old=best(board,dice,b=>count(b)?merit(b):3.75), updated=strategy(board,dice)
    const corrected=best(board,dice)
    const correctedError=value(corrected.reduce(play,board))-optimal
    if(correctedError>1e-10){
      correctedErrors++;correctedLoss+=correctedError
      if(!nonterminalExample || correctedError>nonterminalExample.loss)nonterminalExample={board,dice,corrected,updated,loss:correctedError}
    }
    const error=value(old.reduce(play,board))-optimal
    const v3error=value(updated.reduce(play,board))-optimal
    if(error>1e-10)v1Errors++
    if(v3error>1e-10)v3Errors++
    if(error>maxLoss){maxLoss=error;example={board,dice,old,updated,loss:error}}
    loss+=error;total+=optimal;cases++
  }
  table.set(board.join(','),1+total/36)
  assert(Math.abs(expectedRolls(board)-value(board))<1e-10)
}
assert.equal(cases,2988);assert.equal(v3Errors,0);assert(v1Errors>0)
assert.equal(expectedRolls([1,0,0,0,0,0]),1)
console.log(JSON.stringify({positions:positions.size-1,orderedRollCases:cases,v1Suboptimal:v1Errors,v1TerminalFixOnlySuboptimal:correctedErrors,v1TerminalFixOnlyMeanExcess:correctedLoss/cases,v3Suboptimal:v3Errors,nonterminalExample,meanExcessNextRollsV1:loss/cases,worst:example},null,2))
