"use strict";
const Optics = (() => {
  const dx = [0, 1, 0, -1], dy = [-1, 0, 1, 0];
  const reflected = {"/":[1,0,3,2], "\\":[3,2,1,0], ".":[0,1,2,3]};
  function geometry(rows) {
    if (!Array.isArray(rows) || !rows.length || rows.length > 12 || typeof rows[0] !== "string")
      throw new Error("Use 1 to 12 rows of ASCII cells.");
    const w = rows[0].length, h = rows.length, sockets = [], ports = [];
    if (!w || w > 12 || rows.some(row => typeof row !== "string" || row.length !== w || !/^[?.\/\\]+$/.test(row)))
      throw new Error("Use a rectangular board up to 12 by 12 with . ? / or backslash.");
    rows.forEach((row,y) => [...row].forEach((ch,x) => { if (ch === "?") sockets.push(y*w+x); }));
    if (!sockets.length || sockets.length > 12) throw new Error("Use 1 to 12 hidden sockets.");
    for (let x=0; x<w; x++) ports.push([x,0,2]);
    for (let y=0; y<h; y++) ports.push([w-1,y,3]);
    for (let x=w-1; x>=0; x--) ports.push([x,h-1,0]);
    for (let y=h-1; y>=0; y--) ports.push([0,y,1]);
    return {w,h,sockets,ports,rows:[...rows]};
  }
  function materialize(g, layout) {
    if (typeof layout !== "string" || layout.length !== g.sockets.length || !/^[\/\\]+$/.test(layout))
      throw new Error("Enter one slash or backslash for every lettered socket.");
    const cells = [...g.rows.join("")];
    g.sockets.forEach((pos,i) => cells[pos] = layout[i]);
    return cells;
  }
  function walk(g, cells, x, y, d, steps) {
    const visited = new Set();
    while (x >= 0 && x < g.w && y >= 0 && y < g.h) {
      const pos = y*g.w+x, state = pos*4+d;
      if (visited.has(state)) return {cycle:true};
      visited.add(state);
      const outgoing = reflected[cells[pos]][d];
      if (steps) steps.push({x,y,incoming:d,outgoing});
      d = outgoing;
      x += dx[d]; y += dy[d];
    }
    const exit = y < 0 ? x : x >= g.w ? g.w+y : y >= g.h ? 2*g.w+g.h-1-x : 2*(g.w+g.h)-1-y;
    return {cycle:false, exit};
  }
  function hypothesis(g, layout, port) {
    if (!Number.isInteger(port) || !g.ports[port]) throw new Error("Choose a numbered perimeter port.");
    const steps = [];
    const result = walk(g,materialize(g,layout),...g.ports[port],steps);
    if (result.cycle) throw new Error("A boundary ray entered a cycle.");
    return {port,exit:result.exit,steps};
  }
  function signature(g, layout) {
    const cells = materialize(g, layout);
    return g.ports.map(([x,y,d]) => {
      const result = walk(g,cells,x,y,d);
      if (result.cycle) throw new Error("A boundary ray entered a cycle.");
      return result.exit;
    });
  }
  function compile(spec) {
    const g = geometry(spec.rows);
    if (!["exact","equivalent"].includes(spec.mode)) throw new Error("Mode must be exact or equivalent.");
    const target = signature(g,spec.answer), candidates = [];
    for (let bits=0; bits<2**g.sockets.length; bits++) {
      const layout = g.sockets.map((_,i) => (bits & 2**i) ? "\\" : "/").join("");
      const sig = signature(g,layout);
      candidates.push({layout,sig,key:sig.join(",")});
    }
    return {g,candidates,target,mode:spec.mode,name:spec.name || "Untitled chamber"};
  }
  function rankings(survivors) {
    if (!survivors.length) throw new Error("No layouts fit the evidence.");
    const choices = [];
    survivors[0].sig.forEach((_,port) => {
      const buckets = new Map();
      for (const {sig} of survivors) buckets.set(sig[port],(buckets.get(sig[port]) || 0)+1);
      if (buckets.size>1) choices.push({port,worst:Math.max(...buckets.values()),buckets:[...buckets].sort((a,b)=>a[0]-b[0])});
    });
    return choices.sort((a,b)=>a.worst-b.worst || a.port-b.port);
  }
  const behaviorCount = survivors => new Set(survivors.map(c=>c.key)).size;
  function start(spec) {
    const model = compile(spec);
    return {model,survivors:model.candidates,log:[],draft:Array(model.g.sockets.length).fill("?"),solved:false};
  }
  function probe(state,port) {
    if (!Number.isInteger(port) || port<0 || port>=state.model.g.ports.length) throw new Error("Choose a numbered perimeter port.");
    const exit = state.model.target[port];
    const repeated = state.log.some(p=>p.port===port || p.exit===port);
    if (!repeated) {
      state.survivors = state.survivors.filter(c=>c.sig[port]===exit);
      state.log.push({port,exit,count:state.survivors.length});
    }
    return {port,exit,repeated};
  }
  function guess(state,layout) {
    const {model} = state;
    const sig = signature(model.g,layout);
    const clash = state.log.find(p=>sig[p.port]!==p.exit);
    if (clash) return {kind:"conflict",...clash,predicted:sig[clash.port]};
    if (behaviorCount(state.survivors)>1) return {kind:"open"};
    if (state.survivors.length>1 && model.mode==="exact") return {kind:"ambiguous"};
    state.solved = true;
    state.draft = [...layout];
    return {kind:state.survivors.length>1 ? "equivalent" : "exact"};
  }
  return {geometry,materialize,walk,hypothesis,signature,compile,rankings,behaviorCount,start,probe,guess};
})();
if (typeof module !== "undefined") module.exports = Optics;
