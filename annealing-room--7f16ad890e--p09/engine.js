"use strict";
// Integer heat and stress units. Positive flux flows from left to right.
const Kiln = (() => {
  const labels = ["直通", "隔开 A·B", "隔开 B·C"];
  function initial(level) {
    return {t:[...level.t], s:[0,0,0], left:level.budget, turn:0, status:"playing"};
  }
  function step(level, state, action) {
    if (state.status !== "playing" || ![0,1,2].includes(action) || (action && state.left === 0))
      throw new Error("不可执行的工序");
    const flux = [0,1].map(i => action === i+1 ? 0 : Math.trunc((state.t[i]-state.t[i+1])/4));
    const mixed = [state.t[0]-flux[0],state.t[1]+flux[0]-flux[1],state.t[2]+flux[1]];
    const [bay, power] = level.wind[state.turn];
    const t = mixed.map((v,i) => Math.max(0,v-1-(i===bay ? power : 0)));
    const s = t.map((v,i) => Math.max(0,state.s[i]+Math.abs(v-state.t[i])-level.safe[i]));
    const turn = state.turn+1;
    const cracked = s.findIndex((v,i) => v>level.cap[i]);
    let status = "playing";
    if (cracked>=0) status="cracked";
    else if (turn===level.wind.length) status = t.every(v=>v<=level.target) ? "won" : "hot";
    return {t,s,left:state.left-Number(action>0),turn,status,flux};
  }
  function replay(level, actions) {
    let state=initial(level);
    for (const action of actions) state=step(level,state,action);
    return state;
  }
  function boardsUsed(route) {
    return route.reduce((sum, action) => sum + Number(action !== 0), 0);
  }
  // Explore legal continuations, pruning a prefix once it costs as much
  // as a known victorious route. This returns the exact minimum cost.
  function minimumBoards(level) {
    let minimum = Infinity;
    function visit(state) {
      const spent = level.budget - state.left;
      if (spent >= minimum) return;
      if (state.status === "won") { minimum = spent; return; }
      if (state.status !== "playing") return;
      for (let action = 0; action <= (state.left ? 2 : 0); action++)
        visit(step(level,state,action));
    }
    visit(initial(level));
    return minimum;
  }
  return {initial,step,replay,labels,boardsUsed,minimumBoards};
})();
if (typeof module !== "undefined") module.exports=Kiln;
