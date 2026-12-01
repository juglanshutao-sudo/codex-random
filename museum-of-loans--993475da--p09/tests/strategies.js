const G=require('../game.js');
function plans(seed,policy) {
  let state=G.initial(seed);
  while(state.turn<=12){
    const options=[[null,null],...G.offers(state).flatMap((o,i)=>G.keys.map((_,at)=>[i,at]))];
    let best=null,bestValue=-Infinity;
    for (const move of options){
      const p=G.project(state,...move);
      let value=p.gain;
      if (policy==='term-aware'){
        // Discount an unchanged hang over the next three months, respecting known expiries.
        for(let dt=1;dt<=3&&state.turn+dt<=12;dt++){
          const future=p.wall.map(o=>o&&o.due>=state.turn+dt?o:null);
          const t=G.tally({...state,turn:state.turn+dt},future);
          value+=(t.works+t.pairs+t.focus)*.72**dt;
        }
      }
      if(value>bestValue){bestValue=value;best=move;}
    }
    state=G.close(state,...best);
  }
  return {seed,policy,score:state.total,early:state.history.reduce((n,h)=>n+h.returned.filter(x=>x.reason==='Early').length,0),moves:G.pack(state).moves,monthly:state.history.map(h=>h.gain)};
}
if(require.main===module)console.log(JSON.stringify([7,17,213,1847,4040,6203,9641].flatMap(s=>['immediate','term-aware'].map(p=>plans(s,p))),null,2));
module.exports=plans;
