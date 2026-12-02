// A positive x coordinate measures centimeters past the quay.
(function (root) {
  'use strict';
  const types = [
    { name: 'Girder', w: 32, m: 4, k: 4, color: '#d79444', light: '#edbc75' },
    { name: 'Lattice', w: 40, m: 2, k: 4, color: '#87aaa9', light: '#b6ccbf' },
    { name: 'Ballast', w: 22, m: 7, k: 6, color: '#c06b50', light: '#eca686' },
    { name: 'Sleeper', w: 28, m: 5, k: 8, color: '#ab9c78', light: '#d3c19c' },
    { name: 'Spar', w: 36, m: 3, k: 6, color: '#8e9ead', light: '#bbc6cc' }
  ];
  const sites = [
    { name: 'North Quay', target: 38, limit: 5, seed: 117, stock: [0,1,2], start: [-10,-6,-2] },
    { name: 'Salt Slip', target: 50, limit: 5, seed: 614, stock: [3,2,4], start: [-10,-6,-4] },
    { name: 'East Breakwater', target: 54, limit: 6, seed: 829, stock: [2,3,0], start: [-12,-8,-4] }
  ];
  function contacts(stack) {
    let mass = 0, moment = 0;
    const rows = new Array(stack.length);
    for (let i = stack.length - 1; i >= 0; i--) {
      const a = stack[i], b = stack[i-1];
      mass += a.m;
      moment += a.m * (a.x + a.bias);
      const left = Math.max(a.x-a.w/2, b ? b.x-b.w/2 : -Infinity);
      const right = Math.min(a.x+a.w/2, b ? b.x+b.w/2 : 0);
      const center = moment / mass;
      const margin = Math.min(center-left, right-center);
      const stable = left < right && moment >= left*mass && moment <= right*mass;
      rows[i] = { i, mass, moment, left, right, center, margin, stable };
    }
    return rows;
  }
  function first(site = 0, seed = sites[site]?.seed) {
    if (!Number.isInteger(site) || !sites[site] || !Number.isInteger(seed) || seed < 0 || seed > 999999) throw Error('Invalid contract or seed');
    const def = sites[site];
    const blocks = def.start.map((x, i) => ({ x, w: [36,32,28][i], m: [12,9,6][i], bias: -2, type: [4,0,1][i] }));
    return { site, seed, blocks, stock: [...def.stock], draw: seed, moves: [], status: 'playing', best: reach(blocks) };
  }
  function reach(blocks) { return Math.max(0, ...blocks.map(b => b.x+b.w/2)); }
  function candidate(state, move) {
    if (!Array.isArray(move) || move.length !== 3) throw Error('Invalid lift');
    const [slot, offset, flip] = move;
    if (!Number.isInteger(slot) || slot < 0 || slot > 2 || !Number.isInteger(offset) || offset < -20 || offset > 24 || offset % 2 || ![-1,1].includes(flip)) throw Error('Invalid lift');
    const type = state.stock[slot], t = types[type];
    return { type, x: state.blocks.at(-1).x + offset, w: t.w, m: t.m, bias: t.k*flip };
  }
  function inspect(state, move) {
    const block = candidate(state, move), blocks = [...state.blocks, block], rows = contacts(blocks);
    return { block, blocks, rows, stable: rows.every(r=>r.stable), reach: reach(blocks), critical: rows.reduce((a,b)=>a.margin<=b.margin?a:b) };
  }
  function place(state, move) {
    if (state.status !== 'playing') throw Error('Contract closed');
    const p = inspect(state, move), def = sites[state.site];
    const moves = [...state.moves, [...move]];
    const best = p.stable ? Math.max(state.best, p.reach) : state.best;
    const status = !p.stable ? 'tipped' : best >= def.target ? 'won' : moves.length >= def.limit ? 'out' : 'playing';
    const draw = (Math.imul(1664525,state.draw)+1013904223)>>>0;
    const choices = types.map((_,i)=>i).filter(i=>!state.stock.includes(i));
    const stock = [...state.stock]; stock[move[0]]=choices[(draw>>>16)%choices.length];
    return { ...state, draw, stock, moves, best, blocks: p.blocks, status };
  }
  function replay(data, count = data?.moves?.length) {
    if (!data || data.v !== 1 || !Number.isInteger(data.site) || !Number.isInteger(data.seed) || !Array.isArray(data.moves) || !Number.isInteger(count) || count<0 || count>data.moves.length || data.moves.length>(sites[data.site]?.limit || 0)) throw Error('Invalid replay');
    let state = first(data.site,data.seed);
    for (const move of data.moves.slice(0,count)) state=place(state,move);
    return state;
  }
  function record(state) { return { v:1, site:state.site, seed:state.seed, moves:state.moves.map(m=>[...m]) }; }
  function points(state) {
    const bonus = state.status === 'won' ? 10 * (sites[state.site].limit-state.moves.length+1) : 0;
    return state.best + bonus;
  }
  function forceCSV(data) {
    // Replay from trusted inputs. Never accept a claimed reach or load in a file.
    const final = replay(data);
    let state = first(final.site,final.seed);
    const lines = ['contract,seed,lift,slot,beam,offset_cm,ballast,joint,load_kg,moment_kg_cm,left_cm,right_cm,center_cm,left_torque_kg_cm,right_torque_kg_cm,margin_cm,joint_stable,attempt_reach_cm,standing_reach_cm,status,points'];
    for (const move of final.moves) {
      const p = inspect(state,move);
      state = place(state,move);
      for (const row of p.rows) {
        const leftTorque = row.moment-row.mass*row.left, rightTorque = row.mass*row.right-row.moment;
        lines.push([sites[state.site].name,state.seed,state.moves.length,move[0]+1,types[p.block.type].name,
          move[1],move[2]===-1?'left':'right',row.i?'J'+row.i:'QUAY',row.mass,row.moment,
          row.left,row.right,row.center,leftTorque,rightTorque,row.margin,row.stable,
          p.reach,state.best,state.status,points(state)].join(','));
      }
    }
    return lines.join('\n')+'\n';
  }
  const api = { points, forceCSV, sites, types, first, contacts, reach, candidate, inspect, place, replay, record };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.Yard = api;
})(globalThis);
