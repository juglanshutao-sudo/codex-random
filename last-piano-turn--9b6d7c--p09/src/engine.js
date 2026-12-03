"use strict";
const PianoRules = (() => {
  const shifts = {U:[0,-1],R:[1,0],D:[0,1],L:[-1,0]};
  const actions = [...Object.keys(shifts),"T+","T-","K+","K-"];
  const add = (a,b) => [a[0]+b[0],a[1]+b[1]];
  const equal = (a,b) => a[0]===b[0] && a[1]===b[1];
  const won = (state,level) => state.every((p,i)=>equal(p,level.goal[i]));
  function probe(level,state,action) {
    if (typeof action!=="string"||!actions.includes(action)) throw Error("未知动作");
    let next, sweep=[];
    if (Object.hasOwn(shifts,action)) next=state.map(p=>add(p,shifts[action]));
    else {
      const tailFixed=action[0]==="T";
      const [pivot,tip]=tailFixed ? state : [state[1],state[0]];
      const dx=tip[0]-pivot[0], dy=tip[1]-pivot[1];
      const offset=action[1]==="+" ? [-dy,dx] : [dy,-dx];
      const end=add(pivot,offset);
      next=tailFixed ? [pivot,end] : [end,pivot];
      sweep=[pivot,tip,end,add(tip,offset)];
    }
    const blocked=(sweep.length?sweep:next).filter(([x,y])=>level.rows[y]?.[x]!==".");
    return {next,sweep,blocked};
  }
  function replay(level,moves) {
    if (!Array.isArray(moves)||moves.length>20000) throw Error("单幕步数须在 0 到 20000 之间");
    let state=level.start;
    for (let i=0;i<moves.length;i++) {
      if (won(state,level)) throw Error("落位后的记录含多余动作");
      const transition=probe(level,state,moves[i]);
      if (transition.blocked.length) throw Error("第 "+(i+1)+" 步碰到障碍");
      state=transition.next;
    }
    return state;
  }
  function readRecord(levels,data) {
    if (data?.format!=="last-piano-turn/1"||!Array.isArray(data.acts)||!data.acts.length||data.acts.length>levels.length||typeof data.ended!=="boolean") throw Error("步法格式或幕数有误");
    data.acts.forEach((moves,i)=>{
      const state=replay(levels[i],moves);
      if ((i<data.acts.length-1||data.ended)&&!won(state,levels[i])) throw Error("上一幕尚未落位");
    });
    if (data.ended && data.acts.length!==levels.length) throw Error("尚未完成五幕");
    return {format:data.format,acts:data.acts,ended:data.ended};
  }
  // Each legal move has a legal inverse with the same swept square. A BFS
  // from the oriented goal therefore gives exact remaining distances to it.
  const goalDistances = new WeakMap();
  function distances(level) {
    if (goalDistances.has(level)) return goalDistances.get(level);
    const queue=[level.goal], result=new Map([[String(level.goal),0]]);
    for (let i=0; i<queue.length; i++) {
      const here=queue[i], farther=result.get(String(here))+1;
      for (const action of actions) {
        const {next,blocked}=probe(level,here,action), key=String(next);
        if (blocked.length || result.has(key)) continue;
        result.set(key,farther);
        queue.push(next);
      }
    }
    goalDistances.set(level,result);
    return result;
  }
  function compare(level,state) {
    const costs=distances(level), current=costs.get(String(state)) ?? null;
    const choices=won(state,level) ? [] : actions.map(action=>{
      const transition=probe(level,state,action);
      const remaining=transition.blocked.length ? null : costs.get(String(transition.next)) ?? null;
      const extra=remaining===null || current===null ? null : 1+remaining-current;
      return {action,...transition,remaining,extra};
    });
    return {current,choices};
  }
  function nextHint(level,start) {
    return compare(level,start).choices.find(option=>option.extra===0)?.action;
  }
  return {actions,equal,won,probe,replay,readRecord,nextHint,compare};
})();
if(typeof module!=="undefined") module.exports=PianoRules;
