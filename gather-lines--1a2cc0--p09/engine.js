"use strict";
const Loa = (() => {
  const dirs = [[0,1],[1,1],[1,0],[1,-1],[0,-1],[-1,-1],[-1,0],[-1,1]];
  const compass = ["北","东北","东","东南","南","西南","西","西北"];
  const sign = n => n === 1 ? "玄青" : "朱砂";
  const inside = (x,y) => x >= 0 && x < 8 && y >= 0 && y < 8;
  const square = id => "abcdefgh"[id%8] + (1 + Math.floor(id/8));
  const parse = text => /^[a-h][1-8]$/.test(text) ? text.charCodeAt(0)-97 + (Number(text[1])-1)*8 : -1;
  const setups = {
    defense: ["三着解围","玄青有 28 种走法。哪三着能挡住朱砂的下一手成队？点「两手推演」比较。","e1 f1 g1 e2 c4 d5 e6 e7 e8","a3 c3 d3 e3 a4 e4 a5 b5 a6 c6 d6"],
    classic: ["标准开局","玄青先行。把散在棋盘两端的棋子连成一队。","b1 c1 d1 e1 f1 g1 b8 c8 d8 e8 f8 g8","a2 a3 a4 a5 a6 a7 h2 h3 h4 h5 h6 h7"],
    bridge: ["隔岸相连","玄青三子分成两队。找一步将两队接上。","b2 b3 e3","a8 g7 h7"],
    gift: ["孤子陷阱","朱砂只剩一枚孤子。试着吃它，看看谁先成队。","e4 a1 h1","c4 g7 g8"],
    double: ["同时成团","一手可以让两方都连通。此桌采用行棋方获胜的赛制。","b1 b2 f2","c2 g7 h7"]
  };
  function start(id) {
    if (!Object.hasOwn(setups,id)) throw Error("未知开局");
    const board = Array(64).fill(0);
    for (const side of [1,-1]) {
      for (const s of setups[id][side===1?2:3].split(" ")) board[parse(s)] = side;
    }
    return {board, side:1, winner:null, reason:""};
  }
  const next = (from,[dx,dy],n) => {
    const x = from%8 + n*dx, y = Math.floor(from/8) + n*dy;
    return inside(x,y) ? x+y*8 : -1;
  };
  function rays(board, from) {
    if (!board[from]) return [];
    return dirs.map((dir,i) => {
      const line=[from];
      for (const orientation of [-1,1]) {
        for (let n=1;;n++) {
          const id=next(from,dir,n*orientation);
          if (id < 0) break;
          line.push(id);
        }
      }
      const occupied=line.filter(id=>board[id]!==0);
      const steps=occupied.length, to=next(from,dir,steps);
      let issue=to < 0 ? "出界" : "";
      if (!issue) {
        for (let n=1;n<steps;n++) {
          const id=next(from,dir,n);
          if (board[id]===-board[from]) {issue=square(id)+" 敌子封路"; break;}
        }
      }
      if (!issue && board[to]===board[from]) issue="己子占位";
      return {from,to,steps,line,occupied,issue,dir:compass[i],capture:to>=0 && board[to]===-board[from]};
    });
  }
  function moves(board, side) {
    return board.flatMap((stone,from)=>stone===side?rays(board,from).filter(r=>!r.issue):[]);
  }
  function groups(board,side) {
    const seen=new Set(), result=[];
    board.forEach((stone,id)=>{
      if (stone!==side || seen.has(id)) return;
      const group=[id]; seen.add(id);
      for (let i=0;i<group.length;i++) {
        for (const d of dirs) {
          const j=next(group[i],d,1);
          if (j>=0 && board[j]===side && !seen.has(j)) {group.push(j); seen.add(j);}
        }
      }
      result.push(group);
    });
    return result;
  }
  function after(board,side,r) {
    const b=board.slice();
    b[r.from]=0; b[r.to]=side;
    return b;
  }
  const key = st => st.side+"|"+st.board.join(",");
  function step(state,notation,seen=[]) {
    if (state.winner!==null) throw Error("棋谱在终局之后仍有走法");
    let b=state.board;
    if (notation==="pass") {
      if (moves(b,state.side).length) throw Error("尚有合法着，不能跳过");
    } else {
      if (typeof notation!=="string" || !/^[a-h][1-8]-[a-h][1-8]$/.test(notation)) throw Error("走法须用 a1-b2 格式");
      const [from,to]=notation.split("-").map(parse);
      const r=rays(b,from).find(x=>x.to===to&&!x.issue);
      if (b[from]!==state.side || !r) throw Error("非法着 "+notation);
      b=after(b,state.side,r);
    }
    const nextState={board:b,side:-state.side,winner:null,reason:""};
    const own=groups(b,state.side).length===1, other=groups(b,-state.side).length===1;
    if (own || other) {
      nextState.winner=own ? state.side : -state.side;
      nextState.reason=own&&other?"两方都已连通，行棋方胜。":own?"全队棋子已经连通。":"这次吃子使对方余子连成一队。";
    } else if (seen.filter(k=>k===key(nextState)).length>=2) {
      nextState.winner=0; nextState.reason="相同局面及行棋方第三次出现。";
    }
    return nextState;
  }
  function replay(doc) {
    if (!doc || doc.format!=="gather-lines/1" || !Array.isArray(doc.moves) || doc.moves.length>2000) throw Error("棋谱格式不受支持或超过 2000 手");
    const states=[start(doc.setup)], seen=[key(states[0])];
    for (const notation of doc.moves) {
      const s=step(states.at(-1),notation,seen);
      states.push(s); seen.push(key(s));
    }
    return states;
  }
  const notation = r => square(r.from)+"-"+square(r.to);
  function evaluate(b,side) {
    const a=groups(b,side), o=groups(b,-side);
    if (a.length===1) return 10000;
    if (o.length===1) return -10000;
    const dispersion=parts=>{
      const p=parts.flat();
      let cost=0;
      for (const i of p) for (const j of p) cost+=Math.max(Math.abs(i%8-j%8),Math.abs((i>>3)-(j>>3)));
      return cost/(p.length*p.length);
    };
    return (o.length-a.length)*8 + (dispersion(o)-dispersion(a))*3;
  }
  function computer(state) {
    let best=-Infinity, result="pass";
    for (const m of moves(state.board,state.side)) {
      const b=after(state.board,state.side,m);
      let score=evaluate(b,state.side);
      if (Math.abs(score)<10000) {
        const replies=moves(b,-state.side);
        let worst=Infinity;
        for (const reply of replies) {
          worst=Math.min(worst,-evaluate(after(b,-state.side,reply),-state.side));
          if (worst < best-2) break;
        }
        if (Number.isFinite(worst)) score=worst+.0001*score;
      }
      if (score>best) {best=score; result=notation(m);}
    }
    return result;
  }
  // Each action has either an adjudicated terminal state or a complete table of
  // legal replies, including compulsory passes. History keys include the mover.
  function replyTable(state, history) {
    if (state.winner!==null) return [];
    const notes=s=>{
      const actions=moves(s.board,s.side).map(notation);
      return actions.length ? actions : ["pass"];
    };
    return notes(state).map(move=>{
      const first=step(state,move,history);
      const nextHistory=[...history,key(first)];
      const replies=first.winner===null ? notes(first).map(note=>{
        const end=step(first,note,nextHistory);
        return {note,end};
      }) : [];
      const threats=replies.filter(reply=>reply.end.winner===first.side);
      return {move,first,replies,threats};
    });
  }
  return {dirs,sign,square,parse,setups,start,rays,moves,groups,key,step,replay,notation,computer,replyTable};
})();
if (typeof module!=="undefined") module.exports=Loa;
