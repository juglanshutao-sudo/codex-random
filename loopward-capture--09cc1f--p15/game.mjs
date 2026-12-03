import {diagram,allMoves,movesFrom,apply,opposite,sideName,xy} from './engine.mjs';

export const setups={
  intro:{title:'初识弯道',subtitle:'练习残局',note:'试着从 B5 向北出发，绕过左上内环，捕获 C5。',board:diagram('B5 C3 F1','C5 E4 D2')},
  fork:{title:'四径会合',subtitle:'练习残局',note:'从 B5 选中 E1，比较前往同一终点的不同路径。',board:diagram('B5','E1')},
  full:{title:'十二子开局',subtitle:'标准对局',note:'双方各执十二子。先走出阵列，腾出通向外环的线路。',board:diagram('A1 B1 C1 D1 E1 F1 A2 B2 C2 D2 E2 F2','A5 B5 C5 D5 E5 F5 A6 B6 C6 D6 E6 F6')}
};

export const positionKey = (board,side)=>board.map(p=>p??'.').join('')+side;
export function initial(setup) {
  const board=setups[setup].board.slice();
  return {board,side:'J',quiet:0,result:null,last:null};
}
export function game(setup='intro',mode='local') {
  return {version:1,setup,mode,moves:[],agreement:false};
}
export function advance(frames,m) {
  const cur=frames.at(-1), board=apply(cur.board,m), side=opposite(cur.side);
  const quiet=m.loops?0:cur.quiet+1;
  let result=null;
  if(!board.includes(side)) result={winner:cur.side,text:'对手棋子已全部被吃。'};
  else if(!allMoves(board,side).length) result={winner:cur.side,text:'对手已无合法走法。'};
  else if(quiet>=80) result={winner:null,text:'连续 80 手未吃子，按本机规则和棋。'};
  else {
    const key=positionKey(board,side);
    if(frames.filter(f=>positionKey(f.board,f.side)===key).length>=2)
      result={winner:null,text:'相同局面与走方第三次出现，按本机规则和棋。'};
  }
  return {board,side,quiet,result,last:m};
}
export const compact=m=>[m.from,m.to,m.dir];
export function replay(doc) {
  if(!doc || doc.version!==1 || !Object.hasOwn(setups,doc.setup) || !['solo','local'].includes(doc.mode)
    || !Array.isArray(doc.moves) || doc.moves.length>2048 || typeof doc.agreement!=='boolean')
    throw Error('棋谱格式、开局或模式无效。');
  const frames=[initial(doc.setup)];
  for(const [i,entry] of doc.moves.entries()) {
    const f=frames.at(-1);
    if(f.result || !Array.isArray(entry) || entry.length!==3 ||
       !entry.every(Number.isInteger) || entry[0]<0 || entry[0]>=36 || f.board[entry[0]]!==f.side)
      throw Error('第 '+(i+1)+' 手无效。');
    const m=movesFrom(f.board,entry[0]).find(m=>m.to===entry[1]&&m.dir===entry[2]);
    if(!m) throw Error('第 '+(i+1)+' 手没有这条合法路线。');
    frames.push(advance(frames,m));
  }
  if(doc.agreement) {
    if(doc.mode!=='local'||frames.at(-1).result) throw Error('和棋记录与局面冲突。');
    frames.at(-1).result={winner:null,text:'双方同意和棋。'};
  }
  return frames;
}
export function resultTitle(r) { return r.winner ? sideName[r.winner]+'胜' : '和棋'; }

// Deterministic two-ply negamax. Score captures, threats against distinct
// pieces and control of central crossings. Faster wins outrank material.
function distinct(moves) {
  const seen=new Set();
  return moves.filter(m=>{
    const k=m.from*36+m.to;
    if(seen.has(k)) return false;
    seen.add(k); return true;
  }).sort((a,b)=>Number(!!b.loops)-Number(!!a.loops));
}
function potential(board,side) {
  const moves=allMoves(board,side);
  const targets=new Set(moves.filter(m=>m.loops).map(m=>m.to));
  let value=targets.size*30 + new Set(moves.map(m=>m.to)).size;
  board.forEach((p,i)=>{
    if(p!==side) return;
    const [x,y]=xy(i);
    value+=120+(5-Math.abs(2.5-x)-Math.abs(2.5-y))*2;
  });
  return value;
}
export function choose(board,side,history=[]) {
  const past=new Set(history.map(f=>positionKey(f.board,f.side)));
  let best=null,high=-Infinity;
  const other=opposite(side);
  for(const m of distinct(allMoves(board,side))) {
    const b=apply(board,m);
    const replies=distinct(allMoves(b,other));
    if(!replies.length) return m;
    const repeat=past.has(positionKey(b,other))?6:0;
    let low=Infinity;
    for(const answer of replies) {
      const after=apply(b,answer);
      const value=after.includes(side)?potential(after,side)-potential(after,other):-10000;
      low=Math.min(low,value-repeat);
      if(low<=high) break;
    }
    if(low>high) {high=low; best=m}
  }
  return best;
}
