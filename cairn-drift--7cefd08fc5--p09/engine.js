/* Ordered stone IDs carry colour, origin coordinate and original layer. */
"use strict";
const Cairn = (() => {
  const dirs = [[1,0],[1,-1],[0,-1],[-1,0],[-1,1],[0,1]];
  const cells = [];
  function key(q,r) { return String.fromCharCode(67+q) + (r+3); }
  function xy(k) { return [k.charCodeAt(0)-67, Number(k.slice(1))-3]; }
  for (let r=-2; r<=2; r++) for (let q=-2; q<=2; q++)
    if (Math.abs(q+r)<=2) cells.push(key(q,r));
  function rays(k,n=1) {
    const [q,r]=xy(k);
    return dirs.map(([dq,dr])=>key(q+n*dq,r+n*dr));
  }
  const studies = {
    fork:{name:"断脊",english:"The broken ridge",aim:"移动桥上的棋堆，找出能同时切断两片孤岛的一手。",start:"C3",turn:"W",
      layout:{C3:"W",C2:"B",B2:"BW",B4:"BWB",A5:"W",D3:"B",E3:"A",E2:"AW",D4:"W"}},
    vault:{name:"越湾",english:"Across the inlet",aim:"带着埋藏的锚跃过空地，再查一查对岸通往锚的路径。",start:"B3",turn:"W",
      layout:{B3:"AW",B4:"B",C4:"W",D3:"B",E3:"B",D2:"BW",C2:"W"}},
    still:{name:"静潮",english:"The still tide",aim:"盐白暂时无路可走。让墨绿继续行棋，直到双方都必须停手。",start:null,turn:"W",
      layout:{B3:"BBBW",C3:"A",D3:"B",C2:"B",D2:"B"}}
  };
  function create(study) {
    if (!Object.hasOwn(studies,study)) throw Error("未知棋局");
    const {turn,layout}=studies[study];
    const board=Object.fromEntries(Object.entries(layout).map(([k,s])=>[k,[...s].map((c,i)=>c+k+i)]));
    return {board,turn,passes:0};
  }
  const other=c=>c==="W"?"B":"W";
  const side=stack=>stack.at(-1)[0];
  function goals(state,from) {
    const stack=state.board[from];
    if (state.passes===2 || !stack || side(stack)!==state.turn || rays(from).every(k=>state.board[k])) return [];
    return rays(from,stack.length).filter(k=>state.board[k]);
  }
  function actions(state) {
    if (state.passes===2) return [];
    const moves=Object.keys(state.board).sort().flatMap(k=>goals(state,k).map(to=>[k,to]));
    return moves.length ? moves : [null];
  }
  function paths(board) {
    const parent=new Map();
    const queue=Object.keys(board).filter(k=>board[k].some(id=>id[0]==="A")).sort();
    queue.forEach(k=>parent.set(k,null));
    for (let i=0; i<queue.length; i++)
      for (const n of rays(queue[i]))
        if (Object.hasOwn(board,n) && !parent.has(n)) {parent.set(n,queue[i]); queue.push(n);}
    return Object.fromEntries(queue.map(k=>{
      const route=[k];
      while (parent.get(route.at(-1))) route.push(parent.get(route.at(-1)));
      return [k,route];
    }));
  }
  function step(state,move) {
    if (state.passes>=2) throw Error("棋局已结束");
    const turn=other(state.turn);
    if (move===null) {
      if (actions(state)[0]!==null) throw Error("有合法走法，不能停手");
      return {state:{board:state.board,turn,passes:state.passes+1},lost:{},paths:paths(state.board)};
    }
    if (!Array.isArray(move)||move.length!==2||!move.every(k=>cells.includes(k))||!goals(state,move[0]).includes(move[1]))
      throw Error("非法移动");
    const [from,to]=move;
    const board={...state.board,[to]:[...state.board[to],...state.board[from]]};
    delete board[from];
    const routes=paths(board), lost={};
    for (const k of Object.keys(board)) if (!Object.hasOwn(routes,k)) {lost[k]=board[k]; delete board[k];}
    return {state:{board,turn,passes:0},lost,paths:routes};
  }
  function scores(board) {
    const total={W:0,B:0};
    for (const stack of Object.values(board)) if (side(stack)!=="A") total[side(stack)]+=stack.length;
    return total;
  }
  // Scores only depend on ordered colours; identical-colour stone IDs do not change legality.
  function fingerprint(state) {
    return [state.turn,state.passes,...Object.keys(state.board).sort().map(k=>k+state.board[k].map(t=>t[0]).join(""))].join("|");
  }
  function solve(state,memo=new Map()) {
    const k=fingerprint(state);
    if (memo.has(k)) return memo.get(k);
    const choices=actions(state);
    let value;
    if (!choices.length) {
      const {W,B}=scores(state.board); value=W-B;
    } else {
      const values=choices.map(move=>solve(step(state,move).state,memo));
      value=state.turn==="W"?Math.max(...values):Math.min(...values);
    }
    memo.set(k,value);
    return value;
  }
  function bestReplies(state,memo=new Map()) {
    const value=solve(state,memo);
    return actions(state).filter(move=>solve(step(state,move).state,memo)===value);
  }
  // Play the proposed move first, then preserve its exact minimax value at every reply.
  function variation(state,first,memo=new Map()) {
    const frames=[];
    let move=first;
    do {
      const result=step(state,move);
      frames.push({actor:state.turn,move,...result});
      state=result.state;
      [move]=bestReplies(state,memo);
    } while (move!==undefined);
    return frames;
  }
  function readReplay(data) {
    if (!data||data.format!=="cairn-drift/1"||!Object.hasOwn(studies,data.study)||!Array.isArray(data.moves)||data.moves.length>40)
      throw Error("棋谱格式或棋局无效");
    let state=create(data.study);
    for (const [i,move] of data.moves.entries()) {
      try {state=step(state,move).state;} catch(err) {throw Error("第 "+(i+1)+" 手："+err.message);}
    }
    return {state,study:data.study,moves:data.moves};
  }
  return {cells,xy,rays,studies,create,side,goals,actions,paths,step,scores,solve,bestReplies,variation,readReplay};
})();
if (typeof module==="object" && module.exports) module.exports=Cairn;
