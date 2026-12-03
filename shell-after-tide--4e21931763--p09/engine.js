/* Shell identities are array indices. Widths can repeat without merging shells. */
(function (root, make) {
  const api = make();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Tide = api;
})(typeof globalThis === "object" ? globalThis : this, function () {
  "use strict";
  const levels = [
  {
    "title": "白沙湾",
    "latin": "White Sand Cove",
    "grade": "入门",
    "ideal": [
      7,
      5,
      3,
      8,
      6,
      4
    ],
    "shells": [
      5,
      3,
      2,
      6,
      4,
      2
    ],
    "tides": [
      [
        8,
        7
      ],
      [
        8,
        8
      ],
      [
        7,
        6
      ]
    ],
    "budget": 2
  },
  {
    "title": "双礁汊",
    "latin": "Twin Reef Inlet",
    "grade": "进阶",
    "ideal": [
      7,
      3,
      5,
      6,
      8,
      4
    ],
    "shells": [
      5,
      2,
      3,
      4,
      6,
      2
    ],
    "tides": [
      [
        4,
        6
      ],
      [
        7,
        3
      ],
      [
        4,
        8
      ]
    ],
    "budget": 2
  },
  {
    "title": "月牙岬",
    "latin": "Crescent Point",
    "grade": "挑战",
    "ideal": [
      6,
      5,
      3,
      8,
      7,
      4
    ],
    "shells": [
      4,
      3,
      2,
      6,
      5,
      2
    ],
    "tides": [
      [
        7,
        6
      ],
      [
        5,
        7
      ],
      [
        7,
        8
      ]
    ],
    "budget": 2
  }
];
  function initial(level) {
    return {t:0, left:level.budget, q:[[0,1,2],[3,4,5]], held:[0,1,2,3,4,5], spent:[]};
  }
  function widths(level) { return level.shells.concat(level.tides.flat()); }
  function score(level, state) {
    const sizes = widths(level);
    return state.held.reduce((n,id,crab)=>n + 10 - Math.abs(sizes[id] - level.ideal[crab]),0);
  }
  function actions(state) {
    const options = ["."];
    if (!state.left) return options;
    state.q.forEach((queue,pool)=>{
      const prefix = pool ? "B" : "A";
      for(let k=1;k<queue.length;k++) options.push(prefix+k);
      if(queue.length) options.push(prefix+">");
    });
    return options;
  }
  function reorder(state, action) {
    if (!actions(state).includes(action)) throw Error("非法调位");
    const q=state.q.map(queue=>queue.slice());
    if(action === ".") return q;
    const pool = action[0] === "A" ? 0 : 1;
    if(action[1] === ">") q[1-pool].push(q[pool].shift());
    else {
      const k=Number(action.slice(1));
      [q[pool][k-1],q[pool][k]]=[q[pool][k],q[pool][k-1]];
    }
    return q;
  }
  function run(level, state, action) {
    if(state.t >= level.tides.length) throw Error("此局已结束");
    const q=reorder(state,action), held=state.held.slice(), sizes=widths(level);
    const spent=state.spent.slice(), trace=[];
    q.forEach((queue,pool)=>{
      let offered=6+2*state.t+pool;
      for(const crab of queue) {
        const old=held[crab], ideal=level.ideal[crab];
        const accepts=Math.abs(ideal-sizes[offered]) < Math.abs(ideal-sizes[old]);
        trace.push({pool,crab,offered,old,accepts});
        if (!accepts) break;
        held[crab]=offered;
        offered=old;
      }
      spent.push(offered);
    });
    return {state:{t:state.t+1,left:state.left-(action === "." ? 0 : 1),q,held,spent},trace};
  }
  function replay(level, history) {
    return history.reduce((state,action)=>run(level,state,action).state,initial(level));
  }
  // Enumerate all remaining legal paths. Keep the least costly path on a score tie.
  function alternatives(level,state) {
    if(state.t===level.tides.length) return [];
    return actions(state).map(action=>{
      const step=run(level,state,action);
      const immediate=score(level,step.state);
      const next=alternatives(level,step.state);
      next.sort((a,b)=>b.ceiling-a.ceiling || a.moves-b.moves);
      const best=next[0];
      return {action,immediate,ceiling:best?best.ceiling:immediate,
        moves:(action==="."?0:1)+(best?best.moves:0),
        path:[action,...(best?best.path:[])], trace:step.trace};
    });
  }
  return {levels,initial,widths,score,actions,reorder,run,replay,alternatives};
});
