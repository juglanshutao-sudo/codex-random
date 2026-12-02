'use strict';
const RelayMatch = (() => {
  const {neighbors, axis, path, position, play} = typeof module !== 'undefined' ? require('./engine.js') : Relay;
  const N=7;
  const modes=['solo-first','solo-second','local'];
  function frames(record) {
    const all=[position(N)];
    for (const action of record.moves) all.push(play(all.at(-1),action));
    return all;
  }
  function load(raw) {
    if (!raw || raw.version!==1 || !modes.includes(raw.mode) || !Array.isArray(raw.moves) || raw.moves.length>N*N+1)
      throw new Error('Expected a version 1 Relay Hex match for the 7 × 7 board.');
    const record={version:1,mode:raw.mode,moves:raw.moves.slice()};
    frames(record);
    return record;
  }
  // Small integer shortest-path search. Own stones cost zero, vacant cells
  // cost one, and the opposing stones cannot carry a connection.
  function distance(board,n,color) {
    const best=new Uint16Array(board.length).fill(999);
    const visited=new Uint8Array(board.length);
    const edges=neighbors(n);
    for(let i=0;i<board.length;i++) {
      if (axis(i,n,color)===0 && board[i]!==3-color) best[i]=board[i]===color?0:1;
    }
    for (let round=0;round<board.length;round++) {
      let u=-1,lowest=999;
      for (let i=0;i<best.length;i++) if (!visited[i] && best[i]<lowest) {u=i;lowest=best[i];}
      if(u===-1) break;
      if(axis(u,n,color)===n-1) return lowest;
      visited[u]=1;
      for (const v of edges[u]) if(board[v]!==3-color) {
        best[v]=Math.min(best[v],lowest+(board[v]===color?0:1));
      }
    }
    return 999;
  }
  function winningCells(board,n,color,empty,limit) {
    const results=[];
    for(const i of empty) {
      if(board[i])continue;
      board[i]=color;
      const win=path(board,n,color).length>0;
      board[i]=0;
      if(win)results.push(i);
      if(results.length===limit)break;
    }
    return results;
  }
  function choose(s) {
    if (s.winner) throw new Error('The match is finished.');
    const n=s.n,center=(n-1)/2,side=s.turn,opp=3-side;
    const gap=i=> {
      const x=i%n-center,y=Math.floor(i/n)-center;
      return Math.max(Math.abs(x),Math.abs(y),Math.abs(x+y));
    };
    if(s.ply===0) return Math.floor(n/2)*n+1;
    if(s.ply===1 && gap(s.board.indexOf(1))<=1) return 'swap';
    const empty=s.board.flatMap((v,i)=>v?[]:[i]),board=s.board.slice();
    for(const color of [side,opp]) {
      const [urgent]=winningCells(board,n,color,empty,1);
      if(urgent!==undefined)return urgent;
    }
    // The opponent cannot already finish. Two distinct next-turn wins survive
    // every single reply. A two-move finish needs exactly two remaining gaps.
    if(distance(board,n,side)===2) {
      for(const i of empty) {
        board[i]=side;
        const threats=winningCells(board,n,side,empty,2);
        board[i]=0;
        if(threats.length===2)return i;
      }
    }
    let choice=empty[0], best=-Infinity;
    const near=neighbors(n);
    for (const i of empty) {
      board[i]=side;
      const advantage=distance(board,n,opp)-distance(board,n,side);
      const adjacent=near[i].filter(j=>board[j]===side).length;
      const score=advantage*20-gap(i)*0.8+Math.min(2,adjacent)*0.5;
      board[i]=0;
      if(score>best) { best=score;choice=i; }
    }
    return choice;
  }
  return {frames, load, distance, choose};
})();
if (typeof module !== 'undefined') module.exports=RelayMatch;
