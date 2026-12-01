import {begin,commit,GATES,HABITATS,preview,sum} from './model.mjs';

export function beforeWatch(game, index) {
  if (!Number.isInteger(index) || index < 0 || index >= game.log.length) throw Error('Unknown watch');
  return game.log.slice(0,index).reduce((state,row)=>commit(state,row.gate),begin(game.seed));
}

export function decisions(game,index) {
  const before=beforeWatch(game,index);
  const actual=game.log[index];
  const options=GATES.map((_,gate)=>preview(before,gate));
  return {before,actual,options};
}

export function debrief(game) {
  if (!game.log.length) throw Error('No completed watch');
  const missed=HABITATS.map((_,i)=>sum(game.log.map(row=>row.arrivals[i]-row.sheltered[i])));
  let highlight=null;
  game.log.forEach((row,index)=>{
    const {options}=decisions(game,index);
    const legal=options.filter(Boolean);
    const best=legal.reduce((a,b)=>sum(b.sheltered)>sum(a.sheltered) ? b : a,row);
    const gain=sum(best.sheltered)-sum(row.sheltered);
    const lost=sum(row.arrivals)-sum(row.sheltered);
    if (!highlight || gain>highlight.gain || (gain===highlight.gain && lost>highlight.lost)) {
      highlight={index,gate:best.gate,gain,lost};
    }
  });
  return {missed,highlight};
}
