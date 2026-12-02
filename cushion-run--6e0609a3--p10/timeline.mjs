const text={
 rail:e=>'碰'+(e.sides?.join('、')||'')+'库',
 bumper:()=>'碰木障',
 target:e=>'命中 '+(e.i+1)+' 号靶',
 early:e=>'提前碰到 '+(e.i+1)+' 号靶',
 unbanked:e=>(e.i+1)+' 号靶缺少碰库',
 hazard:()=>'落入陷阱'
};
export const eventText = event => text[event.kind](event);

// Preserve solver order for equal-distance events. A stop belongs to its
// stroke, including quiet strokes which encounter no objects.
export function timeline(play){
 const steps=[];
 let next=0;
 for(const [shot,turn] of play.turns.entries()){
  let rails=0;
  const step=(d,label,ordinal,kind)=>steps.push({shot,d,label,ordinal,kind,next,rails});
  step(0,'白球出发','出杆','start');
  for(const [n,e] of turn.events.entries()){
   if(e.kind==='rail')rails++;
   if(e.kind==='target')next++;
   step(e.d,eventText(e),'接触 '+(n+1)+' / '+turn.events.length,e.kind);
  }
  const result=shot===play.turns.length-1?play.result:turn.result;
  step(turn.distance,({won:'清台成功',hazard:'陷阱收杆',exhausted:'杆数用完',rest:'白球停稳'})[result],'收杆','end');
 }
 return steps;
}
