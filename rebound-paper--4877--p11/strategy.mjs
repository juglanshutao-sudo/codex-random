import {start,play,rng,legal,xy} from './engine.mjs';

function evaluation(s, side, depth) {
  if(s.result) return (s.result.winner===side?1:-1)*(10000+depth*10);
  const [x,y]=xy(s.p), advance=side===0?x:10-x;
  const tempo=s.turn===side?1:-1;
  return 18*advance-2*Math.abs(y-4)+tempo*(5+2*legal(s).filter(m=>s.seen.has(m.to)).length);
}
export function computer(s,seed=0) {
  if(s.result) throw new RangeError('比赛已结束。');
  const side=s.turn, random=rng(seed^(s.p*1999+s.used.size*11321));
  let nodes=0;
  function search(pos,depth,alpha,beta) {
    nodes++;
    if(!depth||pos.result) return evaluation(pos,side,depth);
    const maximize=pos.turn===side;
    let best=maximize?-Infinity:Infinity;
    for(const m of legal(pos)) {
      const value=search(play(pos,m.d),depth-1,alpha,beta);
      best=maximize?Math.max(best,value):Math.min(best,value);
      if(maximize) alpha=Math.max(alpha,best);else beta=Math.min(beta,best);
      if(beta<=alpha) break;
    }
    return best;
  }
  // Each root move uses a full window. Only exactly tied values are seeded.
  const moves=legal(s).map(m=>({d:m.d,value:search(play(s,m.d),2,-Infinity,Infinity),tie:random()}));
  moves.sort((a,b)=>b.value-a.value||b.tie-a.tie);
  return {d:moves[0].d,nodes};
}
export function scoringChain(s,limit=3) {
  const side=s.turn;
  function find(pos,left) {
    if(pos.result) return pos.result.winner===side&&pos.result.reason==='goal'?[]:null;
    if(pos.turn!==side||!left)return null;
    for(const m of legal(pos)) {
      const tail=find(play(pos,m.d),left-1);
      if(tail!==null)return [m.d,...tail];
    }
    return null;
  }
  return find(s,limit);
}
const fallback=[4,1,4,4,7,2,0,4,5,4,6,5,3]; // Legal three-segment scoring puzzle.
export function setup(kind,seed) {
  if(kind==='kickoff') return [];
  if(!['midfield','finish'].includes(kind)) throw new RangeError('未知的开局。');
  const random=rng(seed);
  for(let attempt=0;attempt<48;attempt++) {
    let s=start();const hist=[];
    for(let step=0;step<48;step++) {
      const scored=legal(s).map(m=>{
        const [x,y]=xy(m.to),t=play(s,m.d);
        let weight=random()*4;
        if(y<1||y>7) weight-=1.4;
        if(kind==='finish') weight+=0.45*x;
        else weight-=0.32*Math.abs(x-5);
        return {d:m.d,t,weight};
      }).filter(o=>!o.t.result);
      if(!scored.length) break;
      scored.sort((a,b)=>b.weight-a.weight);
      const chosen=scored[0];s=chosen.t;hist.push(chosen.d);
      const [x,y]=xy(s.p);
      if(s.turn!==0||legal(s).length<2||hist.length<12) continue;
      if(kind==='midfield'&&x>=2&&x<=8&&y>=1&&y<=7&&legal(s).some(m=>s.seen.has(m.to)))return hist;
      if(kind==='finish'&&x>=8&&x<=9) {
        const chain=scoringChain(s,3);
        if(chain&&chain.length>=2)return hist;
      }
    }
  }
  return kind==='finish'?fallback.slice():[3,1,4,4,7,2,0,1,3,5,1,7];
}
