/* Hex Courier rules. Row/column addresses refer to the printed chart, starting at 0. */
(function (root) {
  "use strict";
  const directions = ["E","SE","SW","W","NW","NE","WAIT"];
  const even = [[1,0],[0,1],[-1,1],[-1,0],[-1,-1],[0,-1],[0,0]];
  const odd = [[1,0],[1,1],[0,1],[-1,0],[0,-1],[1,-1],[0,0]];

  function initial(level) { return {x: level.start[0], y: level.start[1], phase: 0, picked: 0, delivered: 0}; }
  function tile(level,x,y) { return level.map[y]?.[x] || " "; }
  function dry(level,x,y,phase) {
    const t = tile(level,x,y);
    return t !== " " && !(level.flood[t] || []).includes(phase);
  }
  function done(level,state) { return state.delivered === (1 << level.mail.length)-1; }
  function step(level,state,action) {
    const d = directions.indexOf(action);
    if (d < 0 || done(level,state)) return null;
    const [dx,dy] = (state.y % 2 ? odd : even)[d];
    const x = state.x + dx, y = state.y + dy, phase = (state.phase + 1) % level.period;
    if (!dry(level,x,y,phase)) return null;
    let {picked,delivered} = state;
    level.mail.forEach(({from,to},i) => {
      const bit = 1 << i;
      if (x === from[0] && y === from[1]) picked |= bit;
      if (picked & bit && x === to[0] && y === to[1]) delivered |= bit;
    });
    return {x,y,phase,picked,delivered};
  }
  function key(s) { return [s.x,s.y,s.phase,s.picked,s.delivered].join("/"); }
  function solve(level,start = initial(level)) {
    const queue = [{state: start, prev: -1, action: null, depth: 0}];
    const seen = new Set([key(start)]);
    const layers = [];
    for (let i=0; i<queue.length; i++) {
      const node = queue[i];
      if (done(level,node.state)) {
        const actions = [];
        for (let n=node; n.prev >=0; n=queue[n.prev]) actions.push(n.action);
        return {minimum: node.depth, witness: actions.reverse(), exhaustedLayers: layers.slice(0,node.depth)};
      }
      layers[node.depth] = (layers[node.depth] || 0) + 1;
      for (const action of directions) {
        const state = step(level,node.state,action);
        if (!state || seen.has(key(state))) continue;
        seen.add(key(state));
        queue.push({state, prev:i, action, depth:node.depth+1});
      }
    }
    return null;
  }
  function replay(level,actions) {
    if (!Array.isArray(actions)) throw Error("Expected an array of moves.");
    let state = initial(level);
    actions.forEach((a,i) => {
      state = step(level,state,a);
      if (!state) throw Error("Illegal action at turn " + (i+1));
    });
    return state;
  }
  const rules = {directions,initial,tile,dry,done,step,solve,replay};
  if (typeof module !== "undefined") module.exports = rules; else root.Rules = rules;
})(globalThis);
