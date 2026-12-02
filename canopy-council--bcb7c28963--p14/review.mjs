import {available, step} from './engine.mjs';

// Replay just the chosen season. The prefix and every later decision in this
// season stay fixed. If the prefix change invalidates a later action, report
// the exact blocked ply instead of substituting a plausible-looking action.
export function restComparison(record,states,ply) {
  if (!Number.isInteger(ply) || ply < 1 || ply > record.moves.length) return {kind:'opening'};
  const season = Math.ceil(ply/4);
  const closing = season*4;
  if (record.moves[ply-1].type==='rest') return {kind:'unchanged',season};
  if (closing>record.moves.length) return {kind:'unfinished',season,missing:closing-record.moves.length};
  let alternative=step(states[ply-1],{type:'rest'});
  for (let j=ply; j<closing; j++) {
    const move=record.moves[j];
    if (move.type!=='rest' && !available(alternative,move.i).includes(move.type))
      return {kind:'blocked',season,ply:j+1,move};
    alternative=step(alternative,move);
  }
  const actual=states[closing];
  const land=[];
  const seeds=[{originalOnly:[],alternativeOnly:[]},{originalOnly:[],alternativeOnly:[]}];
  for(let i=0;i<actual.board.length;i++) {
    const a=actual.board[i], b=alternative.board[i];
    if (a?.player!==b?.player || a?.age!==b?.age) land.push({i,actual:a,alternative:b});
    for(let p=0;p<2;p++){
      const mask=1<<p;
      if (!((actual.seeds[i]^alternative.seeds[i])&mask)) continue;
      const side=actual.seeds[i]&mask?'originalOnly':'alternativeOnly';
      seeds[p][side].push(i);
    }
  }
  return {kind:'compared',season,actual:actual.lastSeason.gain,alternative:alternative.lastSeason.gain,land,seeds};
}
