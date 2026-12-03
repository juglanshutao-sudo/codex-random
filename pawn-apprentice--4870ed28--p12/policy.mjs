// Fraction arithmetic stays small on the finite 3×3 tree.
import {START,HUMAN,BOT,apply,beads,moves,ending,oracle} from './engine.mjs';
function fraction(n,d) {
  let a=n,b=d;
  while (b) [a,b]=[b,a%b];
  return {n:n/a,d:d/a};
}
export function memoryAt(history,round) {
  if (!Number.isInteger(round) || round<0 || round>history.length) throw RangeError('训练轮次越界');
  const memory={};
  for(let i=0;i<round;i++) {
    const p=history[i].penalty;
    if(p) (memory[p.key]??=[]).push(p.token);
  }
  return memory;
}
export function lossBalance(game) {
  if (!game.penalty) return null;
  const entries=game.log[game.penalty.ply-1].decision.beads;
  const before=entries.filter(b=>b.present).length;
  return {before,after:before-1,total:entries.length};
}
export function policyForOpening(memory,opening) {
  const initial=apply(START,opening);
  const cached=new Map();
  function value(board,side) {
    const key=side+board;
    if (cached.has(key)) return cached.get(key);
    const end=ending(board,side);
    let answer;
    if (end) answer={n:end.winner===BOT?1:0,d:1};
    else if (side===HUMAN) {
      answer=moves(board,HUMAN).map(m=>value(apply(board,m),BOT)).reduce((a,b)=>a.n*b.d<=b.n*a.d?a:b);
    } else {
      const available=beads(board,memory).filter(b=>b.present);
      let sum={n:0,d:1};
      for (const bead of available) {
        const v=value(apply(board,bead.move),HUMAN);
        sum=fraction(sum.n*v.d+v.n*sum.d,sum.d*v.d);
      }
      answer=available.length?fraction(sum.n,sum.d*available.length):{n:0,d:1};
    }
    cached.set(key,answer);
    return answer;
  }
  const exact=oracle(initial,BOT);
  const rows=beads(initial,memory).map(bead=>({
    ...bead,canForceWin:exact.options.find(o=>o.move.join()===bead.move.join()).win,
    continuation:value(apply(initial,bead.move),HUMAN)
  }));
  return {probability:value(initial,BOT),rows,board:initial};
}
