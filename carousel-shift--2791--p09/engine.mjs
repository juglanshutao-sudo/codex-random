export const OPS = Object.freeze(["O","I","T","W"]);
export const LABEL = Object.freeze({O:"转外环",I:"转内环",T:"移交",W:"等一拍"});
export const start = level => ({tick:0, positions:level.bags.map(b=>b.start)});
export const gateAt = (level, tick) => level.bridges[tick % level.bridges.length];

export function status(level, state) {
  if (state.positions.every(p=>p===-1)) return "won";
  if (state.positions.some((p,i)=>p!==-1 && state.tick>=level.bags[i].due)) return "lost";
  return "playing";
}

// Offsets 0..5 are outer, 6..11 are inner; -1 marks a delivered piece.
export function step(level, state, op) {
  if (!OPS.includes(op) || status(level,state)!=="playing") return null;
  const p = [...state.positions];
  if (op==="T") {
    const gate=gateAt(level,state.tick), bag=p.indexOf(gate);
    if(gate===null || bag<0 || p.includes(gate+6)) return null;
    p[bag]+=6;
  }
  for(let i=0;i<p.length;i++) {
    if(op==="O" && p[i]>=0 && p[i]<6) p[i]=(p[i]+1)%6;
    if(op==="I" && p[i]>=6) p[i]=6+(p[i]-6+5)%6;
    if(p[i]===level.bags[i].exit+6) p[i]=-1;
  }
  return {tick:state.tick+1,positions:p};
}

export function shortest(level, from=start(level)) {
  if(status(level,from)==="won") return "";
  const queue=[{state:from,parent:-1,move:""}];
  const seen=new Set();
  for (let i=0;i<queue.length;i++) {
    const {state}=queue[i];
    // Earliest visit dominates later visits with identical positions and phase:
    // all constraints are upper deadlines, and all moves cost one tick.
    const key=[state.tick%level.bridges.length,...state.positions].join(",");
    if(seen.has(key)) continue;
    seen.add(key);
    for (const move of OPS) {
      const next=step(level,state,move);
      if(!next) continue;
      if(status(level,next)==="won") {
        let route=move, n=i;
        while(queue[n].parent>=0) {route=queue[n].move+route; n=queue[n].parent;}
        return route;
      }
      if(status(level,next)==="playing") queue.push({state:next,parent:i,move});
    }
  }
  return null;
}

export function replay(level, route) {
  if(typeof route!=="string" || route.length>Math.max(...level.bags.map(b=>b.due)))
    throw new Error("动作记录超出关卡范围");
  let state=start(level);
  for(const [i,op] of [...route].entries()) {
    const next=step(level,state,op);
    if(!next) throw new Error(`第 ${i+1} 拍动作无效`);
    state=next;
  }
  return state;
}
export const pack=(level,route)=>`CS1/${level.id}/${route}`;
export function unpack(levels, code) {
  if(typeof code!=="string" || code.length>120) throw new Error("记录长度无效");
  const m=/^CS1\/(\d{2})\/([OITW]*)$/.exec(code.trim());
  if(!m) throw new Error("格式应为 CS1/关卡/动作");
  const index=levels.findIndex(l=>l.id===m[1]);
  if(index<0) throw new Error("关卡编号不存在");
  replay(levels[index],m[2]);
  return {index,route:m[2]};
}
