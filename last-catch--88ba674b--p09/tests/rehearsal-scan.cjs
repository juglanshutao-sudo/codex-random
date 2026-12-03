'use strict';
const E=require('../engine.js');
function spans(values){
  const out=[];
  for(const v of values){
    const last=out.at(-1);
    if(last && v===last[1]+1)last[1]=v;
    else out.push([v,v]);
  }
  return out;
}
const rows=[];
for(const [index,act] of E.acts.entries()){
  const cue=E.cues(act), row={act:index+1};
  for(const name of ['arms','drops']){
    row[name]=cue[name].map((original,j)=>{
      const success=[];
      for(let shift=-60;shift<=60;shift++){
        const arms=[...cue.arms],drops=[...cue.drops];
        (name==='arms'?arms:drops)[j]+=shift;
        const windows=arms.map(t=>[t,Math.min(t+E.MAX_REACH,act.end)]);
        if(E.perform(act,windows,drops).status==='won')success.push(shift);
      }
      return {original,successful_tick_offsets:spans(success)};
    });
  }
  const performance=E.perform(act,cue.arms.map(t=>[t,t+E.MAX_REACH]),cue.drops);
  row.contacts=performance.marks.map(({release,contact})=>({release,contact}));
  rows.push(row);
}
console.log(JSON.stringify({description:'One event at a time, +/-60 ticks, all other cues held at authored values',rows},null,2));
