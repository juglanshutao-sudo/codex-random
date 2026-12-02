/* Amber Vault. Coordinates are row-major. Legal actions cost one turn. */
(function (root) {
  'use strict';
  const directions = { U:[0,-1], R:[1,0], D:[0,1], L:[-1,0] };
  function neighbor(room, cell, direction) {
    const [dx, dy] = directions[direction];
    const x = cell % room.width + dx, y = Math.floor(cell / room.width) + dy;
    return x < 0 || x >= room.width || y < 0 || y >= room.height ? -1 : y * room.width + x;
  }
  function build(spec) {
    const width = spec.map[0].length, tiles = spec.map.join('').split('');
    if (spec.map.some(row => row.length !== width) || tiles.some(t => !'#.@$o*'.includes(t)))
      throw new Error('Invalid map');
    const room = {...spec, width, height:spec.map.length, tiles};
    const indices = char => tiles.flatMap((t,i) => t === char ? [i] : []);
    room.start = indices('@')[0]; room.amber = indices('$'); room.docks = indices('o');
    if (indices('@').length !== 1 || !room.amber.length || room.amber.length !== room.docks.length || !indices('*').length)
      throw new Error('Maps require one keeper, a bloom, and matching samples and seals');
    // Each simultaneous wave arrives one orthogonal step later. Seals insulate the floor.
    room.arrival = tiles.map(() => Infinity);
    const queue = indices('*');
    for (const i of queue) room.arrival[i] = 0;
    for (let head = 0; head < queue.length; head++) {
      const current = queue[head];
      for (const direction of Object.keys(directions)) {
        const next = neighbor(room,current,direction);
        if (next < 0 || '#o'.includes(tiles[next]) || room.arrival[next] !== Infinity) continue;
        room.arrival[next] = room.arrival[current] + room.period;
        queue.push(next);
      }
    }
    return room;
  }
  const initial = room => ({ keeper:room.start, amber:[...room.amber], used:[], turn:0, status:'active' });
  function step(room, previous, action) {
    if (previous.status !== 'active' || !Object.hasOwn(directions,action)) return previous;
    const next = neighbor(room,previous.keeper,action);
    const blocked = cell => cell < 0 || room.tiles[cell] === '#' || room.arrival[cell] <= previous.turn;
    if (blocked(next)) return previous;
    let amber = previous.amber, used = previous.used;
    if (amber.includes(next)) {
      const beyond = neighbor(room,next,action);
      if (blocked(beyond) || amber.includes(beyond)) return previous;
      amber = amber.filter(i => i !== next);
      if (room.docks.includes(beyond) && !used.includes(beyond))
        used = [...used,beyond].sort((a,b) => a-b);
      else amber = [...amber,beyond].sort((a,b) => a-b);
    }
    const turn = previous.turn + 1;
    let status = 'active';
    if (!amber.length) status = 'won';
    else if (room.arrival[next] <= turn) status = 'keeper-lost';
    else if (amber.some(i => room.arrival[i] <= turn)) status = 'amber-lost';
    else if (turn >= room.limit) status = 'timeout';
    return { keeper:next, amber, used, turn, status };
  }
  function solve(room, start = initial(room)) {
    const nodes = [{ state:start, parent:-1, action:'' }], seen = new Set();
    for (let head = 0; head < nodes.length; head++) {
      const {state} = nodes[head];
      if (state.status === 'won') {
        const path = []; let i = head;
        while (nodes[i].parent >= 0) { path.push(nodes[i].action); i = nodes[i].parent; }
        return { path:path.reverse().join(''), inspected:head+1 };
      }
      for (const action of Object.keys(directions)) {
        const next = step(room,state,action);
        if (next === state || !['active','won'].includes(next.status)) continue;
        // Hazards only grow. An earlier visit to the same arrangement dominates later ones.
        const key = [next.keeper,next.amber.join(','),next.used.join(',')].join('/');
        if (seen.has(key)) continue;
        seen.add(key); nodes.push({ state:next, parent:head, action });
      }
    }
    return {path:null, inspected:nodes.length};
  }
  function advise(room, history) {
    const current=history.at(-1);
    if(current.status==='won')return null;
    // Search the present board first. A failed route may require several undos.
    for(let i=history.length-1;i>=0;i--) {
      if(history[i].status!=='active')continue;
      const result=solve(room,history[i]);
      if(result.path) return {
        rewind:history.length-1-i, direction:result.path[0], remaining:result.path.length
      };
    }
    return null;
  }
  const api = {build,initial,step,solve,advise,neighbor,directions};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.VaultEngine = api;
})(globalThis);
