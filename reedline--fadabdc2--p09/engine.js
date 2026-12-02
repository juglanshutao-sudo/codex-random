// Fanorona-t­sivy. Rows are stored north to south, files west to east.
"use strict";
const Fanorona = (() => {
  const LIGHT = 1, DARK = -1;
  const files = "abcdefghi";
  const name = n => files[n % 9] + (5 - Math.floor(n / 9));
  const pos = s => (5 - Number(s[1])) * 9 + files.indexOf(s[0]);
  const vectors = [[1,0],[-1,0],[0,1],[0,-1],[1,1],[-1,-1],[1,-1],[-1,1]];
  function neighbor(n, dx, dy) {
    const x = n % 9 + dx, y = Math.floor(n / 9) + dy;
    return x >= 0 && x < 9 && y >= 0 && y < 5 ? y * 9 + x : -1;
  }
  const links = Array.from({length:45}, (_, i) => vectors.filter(([x,y]) =>
    !(x && y && i % 2) && neighbor(i,x,y) >= 0
  ).map(([dx,dy]) => ({to:neighbor(i,dx,dy), dx, dy})));
  function position(light, dark) {
    const b = Array(45).fill(0);
    light.forEach(s => b[pos(s)] = LIGHT);
    dark.forEach(s => b[pos(s)] = DARK);
    return b;
  }
  function opening() {
    return [...Array(18).fill(DARK), -1,1,-1,1,0,-1,1,-1,1, ...Array(18).fill(LIGHT)];
  }
  function moves(board, side, chain = null) {
    const captures = [], quiet = [];
    for (let from = 0; from < 45; from++) {
      if (board[from] !== side || (chain && from !== chain.at)) continue;
      for (const {to,dx,dy} of links[from]) {
        if (board[to] || (chain && (chain.path.includes(to) || to-from === chain.direction))) continue;
        for (const mode of ["A","W"]) {
          const sign = mode === "A" ? 1 : -1;
          const ax = dx * sign, ay = dy * sign;
          let n = neighbor(mode === "A" ? to : from, ax, ay);
          const taken = [];
          while (n >= 0 && board[n] === -side) {
            taken.push(n);
            n = neighbor(n, ax, ay);
          }
          if (taken.length) captures.push({from, to, mode, taken});
        }
        if (!chain) quiet.push({from, to, mode:"P", taken:[]});
      }
    }
    return captures.length || chain ? captures : quiet;
  }
  function advance(board, move) {
    const out = board.slice();
    out[move.to] = out[move.from];
    out[move.from] = 0;
    for (const n of move.taken) out[n] = 0;
    return out;
  }
  function follow(chain, move) {
    return {at:move.to, direction:move.to-move.from,
      path:[...(chain ? chain.path : [move.from]), move.to]};
  }
  // Each prefix may end a turn, including a capture with further continuations.
  function turns(board, side) {
    const all = [];
    function walk(b, chain, steps) {
      for (const m of moves(b, side, chain)) {
        const next = advance(b, m), line = [...steps, m];
        all.push({board:next, steps:line});
        if (m.taken.length && next.includes(-side)) walk(next,follow(chain,m),line);
      }
    }
    walk(board,null,[]);
    return all;
  }
  function evaluate(b, side) {
    if (!b.includes(-side)) return 10000;
    if (!b.includes(side)) return -10000;
    let score = 0;
    for (let i = 0; i < b.length; i++) {
      if (!b[i]) continue;
      const center = 6 - Math.abs(i % 9 - 4) - Math.abs(Math.floor(i / 9) - 2);
      score += b[i] * (100 + 0.8 * center + 0.35 * links[i].length);
    }
    return score * side;
  }
  function choose(board, side) {
    const ranked = turns(board,side).map(t => ({...t, value:evaluate(t.board,side)}))
      .sort((a,b) => b.value-a.value);
    let best = null, high = -Infinity;
    // Examine all enemy replies to the top 18 material/position candidates.
    for (const cand of ranked.slice(0,18)) {
      let worst = cand.value;
      if (cand.value < 10000) {
        worst = Infinity;
        for (const reply of turns(cand.board,-side)) {
          worst = Math.min(worst, evaluate(reply.board,side));
          if (worst + cand.value * .005 <= high) break;
        }
        if (worst === Infinity) worst = 10000;
      }
      const value = worst + cand.value * .005;
      if (value > high) { best = cand; high = value; }
    }
    return best;
  }
  function finishFullTurn(board, previousSide, quietBefore, captured, repetitions) {
    const side=-previousSide, quiet=captured ? 0 : quietBefore+1;
    const key=board.join(",")+"/"+side, visits=(repetitions.get(key)||0)+1;
    repetitions.set(key,visits);
    let outcome="";
    if (!moves(board,side).length) outcome=(previousSide===LIGHT ? "Ivory" : "Basalt")+" wins";
    else if (visits>=3) outcome="Draw by repetition";
    else if (quiet>=80) outcome="Draw after 80 quiet turns";
    return {side,quiet,outcome};
  }
  const notation = m => name(m.from)+"–"+name(m.to)+m.mode;
  return {LIGHT,DARK,name,pos,links,moves,advance,follow,turns,choose,position,opening,notation,finishFullTurn};
})();
if (typeof module !== "undefined") module.exports = Fanorona;
