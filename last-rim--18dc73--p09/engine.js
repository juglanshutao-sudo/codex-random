'use strict';
const RimEngine = (() => {
  const rays = [[-1,0],[-1,1],[0,1],[1,1],[1,0],[1,-1],[0,-1],[-1,-1]];
  const opening = '...........................WB......BW...........................';
  const other = p => p === 'B' ? 'W' : 'B';
  const coord = i => 'ABCDEFGH'[i % 8] + (Math.floor(i / 8) + 1);
  function captures(board, side, at) {
    if (!Number.isInteger(at) || at < 0 || at >= 64 || board[at] !== '.') return [];
    const groups = [];
    rays.forEach(([dr, dc], dir) => {
      const flips = [];
      let r = Math.floor(at / 8) + dr, c = at % 8 + dc;
      while (r >= 0 && r < 8 && c >= 0 && c < 8) {
        const i = r * 8 + c;
        if (board[i] === other(side)) flips.push(i);
        else {
          if (board[i] === side && flips.length) groups.push({dir, flips});
          break;
        }
        r += dr; c += dc;
      }
    });
    return groups;
  }
  function moves(board, side) {
    const legal = [];
    for (let i = 0; i < 64; i++) if (captures(board, side, i).length) legal.push(i);
    return legal;
  }
  function place(board, side, at) {
    const groups = captures(board, side, at);
    if (!groups.length) throw new Error('Illegal move');
    const cells = board.split('');
    cells[at] = side;
    for (const group of groups) for (const i of group.flips) cells[i] = side;
    return cells.join('');
  }
  const count = (board, p) => board.split(p).length - 1;
  const memo = new Map();
  function value(board, side) {
    const key = side + board;
    if (memo.has(key)) return memo.get(key);
    const legal = moves(board, side);
    let score;
    if (legal.length) score = Math.max(...legal.map(i => -value(place(board, side, i), other(side))));
    else if (moves(board, other(side)).length) score = -value(board, other(side));
    else score = count(board, side) - count(board, other(side));
    memo.set(key, score);
    return score;
  }
  function rank(board, side) {
    return moves(board, side).map(at => ({at, score:-value(place(board, side, at), other(side))}))
      .sort((a,b) => b.score - a.score || a.at - b.at);
  }
  return {rays, opening, other, coord, captures, moves, place, count, value, rank, clear:()=>memo.clear()};
})();
if (typeof module !== 'undefined') module.exports = RimEngine;
