"use strict";
// Every A lane visits every B lane. Complete pairing requires a single offset.
const Alignment = (() => {
  function inspect(config) {
    const lanes = [
      ...config.rowOffsets.map((value,i)=>({name:"A"+i,value})),
      ...config.colOffsets.map((value,j)=>({name:"B"+j,value})),
    ];
    const targets = [...new Set(lanes.map(lane=>lane.value))];
    const plans = targets.map(target=>{
      const edits=lanes.filter(l=>l.value!==target);
      const distance=edits.reduce((s,l)=>s+Math.abs(l.value-target),0);
      return {target,edits,distance};
    });
    plans.sort((a,b)=>a.edits.length-b.edits.length || a.distance-b.distance ||
      Math.abs(a.target)-Math.abs(b.target) || a.target-b.target);
    const best=plans[0];
    const relativeCells=config.rowOffsets.reduce((s,d)=>
      s+config.colOffsets.filter(c=>c!==d).length,0);
    return {...best,relativeCells,mode:relativeCells?"relative":best.target?"common":"ideal"};
  }
  function repair(config) {
    const {target}=inspect(config);
    return {...config,rowOffsets:config.rowOffsets.map(()=>target),
      colOffsets:config.colOffsets.map(()=>target)};
  }
  return {inspect,repair};
})();
if(typeof module!=="undefined" && module.exports) module.exports=Alignment;
