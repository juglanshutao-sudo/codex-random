// Deterministically compose studies by filtering legal, nonterminal prefixes.
const H=require('../engine.js');
let state=3012479;
function sample(items) {
  state=(Math.imul(1664525,state)+1013904223)>>>0;
  return items[Math.floor(state/2**32*items.length)];
}
const found={};
const summary=nodes=>nodes.map(({move,score,plies})=>[move,score,plies]);
for(let attempt=0;attempt<20000;attempt++){
  const history=[], board=H.empty();
  const vacancies=5+attempt%2;
  let turn=1;
  while(history.length<19-vacancies) {
    const choices=H.cells.flatMap(({id},i)=>{
      if(board[i]) return [];
      board[i]=turn;
      const legal=!H.adjudicate(board,i);
      board[i]=0;
      return legal?[i]:[];
    });
    if(!choices.length) break;
    const i=sample(choices);
    board[i]=turn; turn=3-turn; history.push(H.cells[i].id);
  }
  if(history.length!==19-vacancies) continue;
  const nodes=H.tree(board,turn), best=H.preferred(nodes);
  const only=nodes.filter(n=>n.score===best.score).length===1;
  const save=(k,h=history,ns=nodes)=>{if(!found[k]) found[k]={attempt,history:h,results:summary(ns)};};
  if(only && best.score===1 && best.plies>=3 && nodes.some(n=>n.reason==='three')) {
    if(!found.twin) for(const {id} of H.cells) {
      if(history.includes(id)) continue;
      const h=history.slice(0,-1).concat(id), alt=H.replay(h);
      if(alt.end) continue;
      const ns=H.tree(alt.board,alt.turn), b=H.preferred(ns);
      if(b.score===1 && b.plies>=3 && b.move!==best.move && b.move!==history.at(-1) && best.move!==id && ns.filter(n=>n.score===1).length===1) {
        save('forcing');save('twin',h,ns);break;
      }
    }
  }
  if(only && best.score===0 && best.plies>=4) save('draw');
  for(const n of nodes.filter(n=>n.reason==='four')) {
    const {end}=H.replay(history.concat(n.move));
    if(end.lines.some(l=>l.length===3)) save('cross');
  }
  if(Object.keys(found).length===4) break;
}
if(Object.keys(found).length!==4) throw Error('Failed composition target');
console.log(JSON.stringify(found,null,2));
