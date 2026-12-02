import {routes,seasons,start,step,audit} from '../engine.mjs';
// Prune only unmet deadlines that today's and later orders cannot reach.
export function solve(level) {
  const seen=new Set();
  let visited=0;
  function search(s){
    visited++;
    if(audit(s)!==0) throw Error('不守恒');
    if(s.outcome) return s.outcome==='win'?[]:null;
    const key=JSON.stringify([s.day,s.stock,s.water,s.queue]);
    if(seen.has(key)) return null;
    seen.add(key);
    for(let g=0;g<4;g++){
      let stock=s.stock[g];
      for(let d=s.day;d<Math.min(s.day+routes[g].delay,level.needs.length+1);d++){
        if(d>s.day) stock=Math.min(routes[g].cap,stock+s.queue.filter(p=>p.due===d&&p.to===g).reduce((a,p)=>a+p.amount,0));
        stock-=level.needs[d-1][g]; if(stock<0) return null;
      }
    }
    const options=[];
    for(let g=0;g<4;g++) {
      if(s.day+routes[g].delay>level.needs.length) continue;
      for(let n=1;n<=Math.min(3,s.water);n++) options.push([g,n]);
    }
    options.unshift([-1,0]);
    for(const [g,n] of options){
      const tail=search(step(s,level,g,n));
      if(tail) return [[g,n],...tail];
    }
    return null;
  }
  const actions=search(start(level));
  return {actions,visited};
}
if(import.meta.url===new URL(process.argv[1],'file:').href)
  for(const level of seasons) console.log(level.name,JSON.stringify(solve(level)));
