'use strict';
const Relay = (() => {
  const directions = [[-1,0],[1,0],[0,-1],[0,1],[-1,1],[1,-1]];
  const tables = new Map();
  function neighbors(n) {
    if (tables.has(n)) return tables.get(n);
    const table = Array.from({length:n*n}, (_,i) => {
      const r=Math.floor(i/n), c=i%n, adjacent=[];
      for (const [dr,dc] of directions) {
        const row=r+dr, col=c+dc;
        if (row>=0 && row<n && col>=0 && col<n) adjacent.push(row*n+col);
      }
      return adjacent;
    });
    tables.set(n, table);
    return table;
  }
  function axis(i,n,color) { return color===1 ? Math.floor(i/n) : i%n; }
  function path(board,n,color) {
    const previous=new Int16Array(board.length).fill(-2), queue=[];
    const edges=neighbors(n);
    for (let i=0; i<board.length; i++) {
      if (axis(i,n,color)===0 && board[i]===color) { previous[i]=-1; queue.push(i); }
    }
    for (let head=0; head<queue.length; head++) {
      const cell=queue[head];
      if (axis(cell,n,color)===n-1) {
        const chain=[];
        for (let parent=cell;parent!==-1;parent=previous[parent]) chain.push(parent);
        return chain.reverse();
      }
      for (const next of edges[cell]) {
        if (board[next]===color && previous[next]===-2) {
          previous[next]=cell;
          queue.push(next);
        }
      }
    }
    return [];
  }
  function position(n=7) {
    return {n, board:Array(n*n).fill(0), owners:[0,1], turn:1, ply:0, winner:0, chain:[]};
  }
  function play(s, action) {
    if (s.winner) throw new Error('The connection is complete.');
    if (action==='swap') {
      if (s.ply!==1) throw new Error('Sides can be exchanged only on turn two.');
      return {...s, owners:[1,0], ply:2};
    }
    if (!Number.isInteger(action) || action<0 || action>=s.board.length) throw new Error('Unknown cell.');
    if (s.board[action]) throw new Error('That cell already has a relay.');
    const board=s.board.slice();
    board[action]=s.turn;
    const chain=path(board,s.n,s.turn);
    return {...s, board, ply:s.ply+1, turn:3-s.turn, winner:chain.length?s.turn:0, chain};
  }
  return {neighbors, axis, path, position, play};
})();
if (typeof module !== 'undefined') module.exports=Relay;
