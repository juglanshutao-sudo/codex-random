"use strict";
const Hex = (() => {
  const cells = [];
  for (let r = -2; r <= 2; r++) {
    for (let q = -2; q <= 2; q++) {
      if (Math.abs(q + r) <= 2) cells.push({q, r, id: String.fromCharCode(67+r)+(q+3)});
    }
  }
  const index = new Map(cells.map(({q,r},i)=>[[q,r].join(","),i]));
  const axes = [[1,0],[0,1],[1,-1]];
  function empty() { return Array(19).fill(0); }
  function adjudicate(board, last) {
    const {q,r} = cells[last], color = board[last], lines = [];
    if (!color) throw Error("裁判需要最后一手");
    for (const [dq,dr] of axes) {
      const line = [last];
      for (const dir of [-1,1]) {
        for (let s=1; ; s++) {
          const i=index.get([q+dir*s*dq,r+dir*s*dr].join(","));
          if (board[i]!==color) break;
          if(dir<0) line.unshift(i); else line.push(i);
        }
      }
      if (line.length>=3) lines.push(line);
    }
    if(lines.some(l=>l.length>=4)) return {winner:color, reason:"four", lines};
    if(lines.length) return {winner:3-color,reason:"three",lines};
    if(!board.includes(0)) return {winner:0,reason:"draw",lines};
    return null;
  }
  function replay(moves) {
    const board=empty();
    let end=null, turn=1;
    for(const id of moves) {
      const i=cells.findIndex(c=>c.id===id);
      if (i<0 || board[i] || end) throw Error("棋谱含有非法着手 "+id);
      board[i]=turn;
      end=adjudicate(board,i);
      turn=3-turn;
    }
    return {board,turn,end};
  }
  // Each child score uses the viewpoint of the person making that move.
  function tree(board,turn) {
    if(board.filter(x=>!x).length>7) throw Error("最多七个空位可穷举");
    const branches=[];
    for(let i=0;i<board.length;i++) {
      if(board[i]) continue;
      const next=board.slice();
      next[i]=turn;
      const end=adjudicate(next,i);
      const node={move:cells[i].id};
      if(end) {
        node.score=end.winner===0 ? 0 : end.winner===turn ? 1 : -1;
        node.plies=1;
        node.reason=end.reason;
      } else {
        node.replies=tree(next,3-turn);
        const best=preferred(node.replies);
        node.score=-best.score || 0;
        node.plies=1+best.plies;
      }
      branches.push(node);
    }
    return branches;
  }
  function preferred(nodes) {
    return nodes.reduce((a,b)=>{
      if(b.score!==a.score) return b.score>a.score ? b:a;
      if(b.score<0) return b.plies>a.plies ? b:a;
      return b.plies<a.plies ? b:a;
    });
  }
  return {cells, empty, adjudicate, replay, tree, preferred};
})();
if(typeof module!=="undefined") module.exports=Hex;
