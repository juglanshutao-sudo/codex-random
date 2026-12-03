/* Two-slot routing on a closed packet. Units are mm in the fixed sheet frame. */
(function (root) {
  "use strict";
  const m=typeof module==="undefined"?root.PacketWitness:require("./model");
  const stock={length:46,width:8,slotX:[65,85],slotY:[28,38],windowS:28,windowSize:4,axisY:33};
  const marks=[
    {id:"L",x:20,symbol:"△"},{id:"L",x:30,symbol:"○"},
    {id:"R",x:120,symbol:"○"},{id:"R",x:130,symbol:"△"}
  ];
  const histories=["LR","RL"],directions=["E","W"];
  const observation={window:"○",tip:"W"};
  function route(history,direction){
    if(!directions.includes(direction))throw Error("穿带方向须为 E 或 W");
    const center=(stock.slotX[0]+stock.slotX[1])/2;
    const sign=direction==="E"?1:-1;
    const start=center-sign*stock.length/2;
    const windowX=start+sign*stock.windowS;
    const hit=m.inspect(m.cases.harbour,history,[windowX,stock.axisY]);
    const top=hit.top.slice(0,-1);
    const figure=m.walk(m.cases.harbour,history).at(-1).find(f=>f.id===top);
    const [ox,oy]=figure.folds.reduceRight((p,a)=>m.reflect(p,a),[windowX,stock.axisY]);
    const mark=marks.find(p=>p.id===top && p.x===ox && oy===stock.axisY);
    if (!mark)throw Error("窗孔下没有登记墨记");
    return {key:history+direction,history,direction,entry:stock.slotX[sign===1?0:1],exit:stock.slotX[sign===1?1:0],
      tipX:start+sign*stock.length,tip:direction,windowX,original:[ox,oy],window:mark.symbol,top:hit.top};
  }
  function candidates(observed=observation,stage=2){
    if(![1,2].includes(stage))throw Error("检验轮次须为 1 或 2");
    return histories.flatMap(h=>directions.map(d=>{
      const r=route(h,d);
      const conflict=r.window!==observed.window?"K":stage===2&&r.tip!==observed.tip?"T":null;
      return {...r,conflict};
    }));
  }
  const api={stock,marks,histories,directions,observation,route,candidates};
  if(typeof module==="undefined")root.PaperLock=api;else module.exports=api;
})(globalThis);
