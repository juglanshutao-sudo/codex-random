/* All coordinates are mm in the stationary, face-up starting sheet. */
(function (root) {
  "use strict";
  const rect=(a,b,c,d)=>[[a,b],[c,b],[c,d],[a,d]];
  const cases={
    harbour:{name:"失踪的外封",number:"01",width:150,height:60,pin:[65,19],
      faces:{L:rect(0,0,50,60),M:rect(50,0,100,60),R:rect(100,0,150,60)},
      axes:{L:[-1,0,-50],R:[1,0,100]},histories:["LR","RL"],
      clues:[{id:"H",kind:"holes",value:[[35,19],[65,19],[135,19]]},{id:"A",kind:"top",value:"R−"}]},
    compass:{name:"偏航的针眼",number:"02",width:80,height:80,pin:[31,61],
      faces:{N:[[0,0],[80,0],[40,40]],E:[[80,0],[80,80],[40,40]],S:[[80,80],[0,80],[40,40]],W:[[0,80],[0,0],[40,40]]},
      axes:{D:[1,-1,0],U:[-1,-1,-80]},histories:["D","U"],
      clues:[{id:"F",kind:"count",value:2},{id:"P",kind:"holes",value:[[31,61],[61,31]]}]}
  };
  const labels={LR:"先左翼，再右翼",RL:"先右翼，再左翼",D:"东北角沿 ↘ 折入",U:"西北角沿 ↙ 折入"};
  function signed(p,[a,b,c]){return a*p[0]+b*p[1]-c;}
  function reflect(p,axis){
    const [a,b]=axis,t=2*signed(p,axis)/(a*a+b*b);
    return [p[0]-t*a,p[1]-t*b];
  }
  function initial(c){return Object.entries(c.faces).map(([id,poly])=>({id,poly,folds:[]}));}
  function fold(stack,axis){
    const fixed=[],moving=[];
    for(const f of stack){
      const distances=f.poly.map(p=>signed(p,axis));
      if(Math.min(...distances)<0 && Math.max(...distances)>0)throw Error("折轴穿过未拆分的纸片");
      if(Math.max(...distances)>0) moving.push({id:f.id,poly:f.poly.map(p=>reflect(p,axis)),folds:[...f.folds,axis]});
      else fixed.push(f);
    }
    if(!moving.length)throw Error("铰线外没有可翻起的纸层");
    return [...fixed,...moving.reverse()];
  }
  function inside(poly,p){
    const side=poly.map((a,i)=>{const b=poly[(i+1)%poly.length];return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]);});
    if(side.some(x=>x>0)&&side.some(x=>x<0))return false;
    if(side.includes(0)) throw Error("孔在边界上，请把定位点移入纸片内部");
    return true;
  }
  const tag=f=>f.id+(f.folds.length%2?"−":"+");
  function walk(c,h){
    if(!c.histories.includes(h))throw Error("折史不在本案动作卡内");
    const steps=[initial(c)];
    for(const a of h)steps.push(fold(steps.at(-1),c.axes[a]));
    return steps;
  }
  function inspect(c,h,p=c.pin){
    const layers=walk(c,h).at(-1).filter(f=>inside(f.poly,p));
    if(!layers.length)throw Error("定位点在纸包外");
    const holes=layers.map(f=>f.folds.reduceRight((q,axis)=>reflect(q,axis),p)).sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
    return {count:layers.length,holes,top:tag(layers.at(-1)),bottomToTop:layers.map(tag)};
  }
  function matchesEvidence(actual, clue){
    if(clue.kind==="holes"){
      // Hole records are an unordered multiset; preserve repeats and the source record.
      const sorted=points=>[...points].sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
      return JSON.stringify(sorted(actual))===JSON.stringify(sorted(clue.value));
    }
    return JSON.stringify(actual)===JSON.stringify(clue.value);
  }
  function judge(c,level){
    if(![1,2].includes(level))throw Error("证据阶段须为 1 或 2");
    return c.histories.map(history=>{
      const result=inspect(c,history);
      const conflict=c.clues.slice(0,level).find(k=>!matchesEvidence(result[k.kind],k));
      return {history,...result,firstConflict:conflict?{id:conflict.id,expected:conflict.value,actual:result[conflict.kind]}:null};
    });
  }
  const api={cases,labels,reflect,fold,walk,tag,inspect,judge,inside};
  if(typeof module!=="undefined")module.exports=api;else root.PacketWitness=api;
})(globalThis);
