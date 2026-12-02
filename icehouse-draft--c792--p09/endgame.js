// The table varies the future policy of BOTH captains. It never changes how
// the live Skipper plays and never writes anything into the replay record.
import {pairs,score,step} from './engine.js';
export const ENDGAME_LIMIT=12;
export function solveEndgame(start) {
  const remaining=start.board.filter(Boolean).length;
  if(remaining>ENDGAME_LIMIT)throw Error('Endgame analysis opens at 12 surviving blocks.');
  // Orders and the type of each coordinate stay fixed during a search.
  // Stock affects future shipments. Scores already earned are added outside
  // the cache, so equivalent remainders can reuse the same future margin.
  const memory=new Map();
  function positionKey(s){
    return s.turn+'|'+s.board.map(b=>b?.value??0).join('')+'|'+s.players.map(p=>p.stock.join(',')).join('|');
  }
  function move(s,pair){
    const next=step(s,pair),m=next.log.at(-1),tail=visit(next);
    const value=(m.base+6*m.ships)*(s.turn?-1:1)+tail.value;
    return {value,line:[pair,...tail.line]};
  }
  function visit(s){
    const key=positionKey(s);
    if(memory.has(key))return memory.get(key);
    let best=null;
    for(const pair of pairs(s.board)){
      const candidate=move(s,pair);
      if(!best || (s.turn?candidate.value<best.value:candidate.value>best.value))best=candidate;
    }
    const result=best??{value:0,line:[]};
    memory.set(key,result);
    return result;
  }
  const current=score(start.players[0])-score(start.players[1]);
  const choices=pairs(start.board).map(pair=>{
    const outcome=move(start,pair);
    return {pair,margin:current+outcome.value,line:outcome.line};
  });
  choices.sort((a,b)=>start.turn?a.margin-b.margin:b.margin-a.margin);
  return {actor:start.turn,remaining,positions:memory.size+1,margin:choices[0]?.margin??current,choices};
}
