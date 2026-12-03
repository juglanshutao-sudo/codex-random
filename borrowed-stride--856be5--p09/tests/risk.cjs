const G=require("../engine.js");
for(const m of G.maps){
  let example=null,count=0;
  function walk(s,path){
    if(s.end) return;
    const side=s.turn%2, sign=side?-1:1, options=[0,1].map(k=>{
      const real=G.play(m,s,k), ablated=G.play(m,s,k,false);
      return {k,own:G.coord(real.receipt.own.to),rem:m.dist[side][real.receipt.own.to],
        forced:real.receipt.forced&&G.coord(real.receipt.forced.to),
        result:sign*Math.sign(G.value(m,real.state,12)),
        without:sign*Math.sign(G.value(m,ablated.state,12))};
    });
    const [a,b]=options;
    if(a.forced!==b.forced && (a.rem-b.rem)*(a.result-b.result)>0 &&
      Math.sign(a.result-b.result)!==Math.sign(a.without-b.without)){
      count++;
      if(!example||path.length<example.path.length)example={path,acting:side,options};
    }
    [0,1].forEach(k=>walk(G.play(m,s,k).state,[...path,k]));
  }
  function beat(s,path){
    if(s.end)return s.end.winner===0?path:null;
    const options=s.turn%2?[G.computer(m,s)]:[0,1];
    for(const k of options){const win=beat(G.play(m,s,k).state,[...path,k]);if(win)return win;}
    return null;
  }
  walk(G.initial(m),[]);
  console.log(JSON.stringify({map:m.name,greedyReversals:count,example,winningTranscript:beat(G.initial(m),[])},null,2));
}
