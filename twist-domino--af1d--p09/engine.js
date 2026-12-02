// Rules and deterministic open-information search, shared by the browser and tests.
(function (root) {
  'use strict';
  const LENGTH = 6;
  const PACK = 4;
  function randomFrom(text) {
    let state = 2166136261;
    for (const letter of text) state = Math.imul(state ^ letter.charCodeAt(0), 16777619);
    return () => {
      state |= 0;
      state = state + 0x6D2B79F5 | 0;
      let x = Math.imul(state ^ state >>> 15, 1 | state);
      x = x + Math.imul(x ^ x >>> 7, 61 | x) ^ x;
      return ((x ^ x >>> 14) >>> 0) / 4294967296;
    };
  }
  function start(seed) {
    if (typeof seed !== 'string' || !seed.trim() || seed.length > 48) throw Error('Choose a seed of 1–48 characters.');
    seed = seed.trim();
    const rand = randomFrom(seed);
    const pip = () => 1 + Math.floor(rand() * 3);
    const pair = () => [pip(), pip()];
    const anchor = pair();
    while (anchor[1] === anchor[0]) anchor[1] = pip();
    const deck = Array.from({length: LENGTH * 2}, (_, i) => {
      const tile = {id: i + 1, left: pair(), right: pair()};
      // Each market has at least one approachable first junction.
      if (i === 0) tile.left = anchor.slice();
      return tile;
    });
    return {seed, anchor, deck, rack: deck.slice(0, PACK), taken: [], turn: 0,
      players: [0, 1].map(() => ({tip: anchor, swaps: 2, score: 0, track: []}))};
  }
  function ends(tile, rev, swap) {
    const left = rev ? tile.right : tile.left;
    const right = rev ? tile.left : tile.right;
    return swap ? [[left[1],left[0]],[right[1],right[0]]] : [left,right];
  }
  function match(a, b) {
    const count = Number(a[0] === b[0]) + Number(a[1] === b[1]);
    return count === 2 ? 3 : count;
  }
  function preview(state, action) {
    if (!action || typeof action.rev !== 'boolean' || typeof action.swap !== 'boolean') throw Error('Invalid orientation.');
    const tile = state.rack.find(t => t.id === action.id);
    const p = state.players[state.turn];
    if (!tile || (action.swap && p.swaps < 1) || p.track.length >= LENGTH) throw Error('Illegal draft.');
    const [left,right] = ends(tile, action.rev, action.swap);
    const joint = match(p.tip, left);
    const closing = p.track.length === LENGTH - 1;
    const target = [state.anchor[1],state.anchor[0]];
    const seam = closing ? 2 * match(right, target) : 0;
    return {id:tile.id, rev:action.rev, swap:action.swap, left,right, joint, closing,seam, gain:joint+seam};
  }
  function advance(state, action, refill = true) {
    const move = preview(state, action);
    const p = state.players[state.turn];
    const players = state.players.slice();
    players[state.turn] = {tip:move.right, swaps:p.swaps - Number(move.swap), score:p.score + move.gain, track:[...p.track,move]};
    const taken = [...state.taken, {id:move.id,rev:move.rev,swap:move.swap}];
    let rack = state.rack.filter(t => t.id !== move.id);
    if (refill && !rack.length) rack = state.deck.slice(taken.length,taken.length + PACK);
    return {...state,players,taken,rack,turn:1-state.turn};
  }
  function moves(state) {
    const list = [];
    for (const tile of state.rack) {
      const seen = new Set();
      for (const swap of [false,true]) for (const rev of [false,true]) {
        if (swap && !state.players[state.turn].swaps) continue;
        const key = ends(tile,rev,swap).flat().join('');
        if (seen.has(key)) continue;
        seen.add(key);
        list.push({id:tile.id,rev,swap});
      }
    }
    return list;
  }
  function value(state, side) {
    const worth = p => p.score + (p.track.length < LENGTH ? 0.28*p.swaps : 0);
    return worth(state.players[side]) - worth(state.players[1-side]);
  }
  function choose(state) {
    if (!state.rack.length) throw Error('No tiles left.');
    const side = state.turn;
    let nodes = 0;
    function search(s, alpha, beta) {
      nodes++;
      if (!s.rack.length) return value(s,side);
      const max = s.turn === side;
      let best = max ? -Infinity : Infinity;
      for (const move of moves(s)) {
        const score = search(advance(s,move,false),alpha,beta);
        best = max ? Math.max(best,score) : Math.min(best,score);
        if (max) alpha = Math.max(alpha,best); else beta = Math.min(beta,best);
        if (beta <= alpha) break;
      }
      return best;
    }
    let best = -Infinity, action;
    for (const m of moves(state)) {
      const score = search(advance(state,m,false),best,Infinity);
      if (score > best) { best = score; action = m; }
    }
    return {action, value:best,nodes};
  }
  function record(state) { return {version:1,seed:state.seed,moves:state.taken}; }
  function restore(data, count) {
    if (!data || data.version !== 1 || !Array.isArray(data.moves) || data.moves.length > LENGTH*2) throw Error('Unsupported replay.');
    return data.moves.slice(0,count ?? data.moves.length).reduce((s,m) => advance(s,m),start(data.seed));
  }
  const api = {LENGTH,PACK,start,match,ends,preview,moves,advance,choose,record,restore};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.Twist = api;
})(globalThis);
