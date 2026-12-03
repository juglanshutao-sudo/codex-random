import {BALLS,coord,distance,gate,landings,live,play,reach} from './engine.mjs';

// Pair only consecutive recorded split + successful hoop, when another hoop remains.
export function reviewTurns(states,actions){
  const turns=[];
  for(let i=1;i<actions.length;i++){
    if(actions[i-1].kind!=='split'||actions[i].kind!=='gate') continue;
    const before=states[i-1],after=states[i+1];
    if(after.score!==before.score+1||after.score===after.hoops.length) continue;
    turns.push({before,actual:actions[i-1],after,number:before.strokes+1,hoop:after.score});
  }
  return turns;
}
export function otherChoices(turn){
  return landings(turn.before,'other',turn.actual.blue).filter(p=>p!==turn.actual.other);
}
export function evaluateLeave(turn,other){
  const afterSplit=play(turn.before,{...turn.actual,other});
  const ran=gate(afterSplit)==='forward' && afterSplit.phase==='shot';
  const s=ran?play(afterSplit,{kind:'gate'}):afterSplit;
  const balls=[1,2,3].map(i=>({
    ball:BALLS[i],position:coord(s.balls[i]),steps:distance(s.balls[0],s.balls[i]),
    live:live(s,i),available:s.phase==='shot'&&reach(s,i)
  }));
  return {ran,blue:coord(s.balls[0]),balls,phase:s.phase,score:s.score,reason:s.reason,ready:s.phase==='shot'&&gate(s)==='forward'};
}
