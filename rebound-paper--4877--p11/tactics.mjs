import {legal,play} from './engine.mjs';

// Exact terminal results within three drawn segments. Zero at a nonterminal
// horizon has no positional meaning. A remaining turn may belong to either side.
export function compareMoves(state) {
  if (state.result) return {moves:[],nodes:0};
  const side=state.turn;
  let nodes=0;
  function examine(position,remaining) {
    nodes++;
    if (position.result) {
      const value=(position.result.winner===side?1:-1)*(10+remaining);
      return {value,line:[]};
    }
    if (!remaining) return {value:0,line:[]};
    const maximize=position.turn===side;
    let best=null;
    for (const move of legal(position)) {
      const child=examine(play(position,move.d),remaining-1);
      if (!best || (maximize?child.value>best.value:child.value<best.value))
        best={value:child.value,line:[move.d,...child.line]};
    }
    return best;
  }
  const moves=legal(state).map(move=>{
    const continuation=examine(play(state,move.d),2);
    return {d:move.d,value:continuation.value,line:[move.d,...continuation.line]};
  });
  moves.sort((a,b)=>b.value-a.value||a.d-b.d);
  return {moves,nodes};
}
