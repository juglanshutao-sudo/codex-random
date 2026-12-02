import {analyze,bite,coord,safeMoves,strategy} from './engine.mjs';

export function solve(action,rows){
  if(action==='certificate')return strategy(rows);
  const here=analyze(rows);
  if(action==='hint'){
    const position=here.win?bite(rows,here.move):rows;
    here.replies=safeMoves(position).map(move=>{
      const answer=analyze(bite(position,move)).move;
      return [coord(move),answer?coord(answer):null];
    });
  }
  return here;
}
