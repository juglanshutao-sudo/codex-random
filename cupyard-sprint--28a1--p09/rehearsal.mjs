import {act,replay,setup} from './engine.mjs';

// Use event indices as well as time: two input events can share the same millisecond.
export function locateDrops(record){
  const s=setup(record.mode,record.lead),marks=[];
  record.events.forEach((event,index)=>{
    const old=s.drops.length;act(s,event);
    if(s.drops.length>old)marks.push({index,event,fall:s.drops.at(-1)});
  });
  return marks;
}
export function atEvent(record,index){
  return replay({...record,events:record.events.slice(0,index+1)});
}
export function tryCorrection(state,event,mark){
  const before=state.hands[mark.event.hand],pile=state.piles[event.station];
  const atTarget=pile?.[event.slot],phase=state.phase;
  act(state,event);
  return event.type==='touch'&&event.hand===mark.event.hand&&!state.fall&&
    state.hands[event.hand]<before&&pile?.[event.slot]>atTarget&&
    (phase==='down'||atTarget===0);
}
