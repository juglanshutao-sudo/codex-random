import {corners,adjacent,targets,move,movesFor} from './engine.mjs';
function distance(a,b) {return Math.abs(a%11-b%11)+Math.abs(Math.floor(a/11)-Math.floor(b/11));}
function score(state) {
  const b = state.board, king = b.indexOf('K'), spaces = targets(b,king);
  const exits = spaces.filter(i => corners.includes(i)).length;
  const distanceToCorner = Math.min(...corners.map(i=>distance(i,king)));
  const pressure = adjacent(king).filter(i=>b[i]==='A').length;
  let material = 0, siege = 0;
  b.forEach((p,i)=>{
    if (p==='A') {material -= 21; siege += Math.max(0,5-distance(king,i));}
    if (p==='D') material += 33;
  });
  return material + 72*exits + 2*spaces.length - 4*distanceToCorner - 7*pressure - siege;
}
export function choose(state) {
  const side = state.side, sign = side==='D'?1:-1;
  const options = movesFor(state.board,side).map(([from,to])=>{
    const next = move(state.board,side,from,to);
    return {from,to,next,value:sign*score(next)};
  });
  const win = options.find(o=>o.next.result?.winner===side);
  if(win)return [win.from,win.to];
  options.sort((a,b)=>b.value-a.value);
  // Compare the opponent's strongest reply to the six leading candidates.
  for(const o of options.slice(0,6)) {
    let worst=Infinity;
    for(const [f,t] of movesFor(o.next.board,o.next.side)){
      const reply=move(o.next.board,o.next.side,f,t);
      const val=reply.result?.winner===o.next.side?-10000:sign*score(reply);
      worst=Math.min(worst,val);
      if(worst===-10000)break;
    }
    o.robust=0.88*worst+0.12*o.value;
  }
  const best=options.slice(0,6).sort((a,b)=>b.robust-a.robust)[0];
  return best?[best.from,best.to]:null;
}
