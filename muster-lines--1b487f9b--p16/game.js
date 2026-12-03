(function(global){
'use strict';
const e=global.Tide||(typeof require!=='undefined'&&require('./engine'));
const scenarios={
 full:{name:'标准开局',goal:'让你的所有余子沿横、竖或斜向接成一队。',start:e.initial},
 single:{name:'一手靠泊',goal:'靛方先行。寻找唯一可立即合队的落点。',start:()=>e.setup('f5 g5 c4','b7 g4 b8 b4','c3')},
 trap:{name:'危险的捕获',goal:'靛方先行。试找会让朱方立即合队的吃子，再撤回改走安全着。',start:()=>e.setup('e7 e8 a1 b4','c7 b6 g5 a7','b3')},
 openlane:{name:'别替对手开航',goal:'靛方先走 a5 → b4。比较潮标原地与移至 a5，哪条航道会变危险？',start:()=>e.setup('a6 f8 c8 a5','c6 b5 a2 a7','g2')},
 beacon:{name:'关掉航道',goal:'靛方先走 e4 → e7。比较两种用标选择，哪一种能封住朱方下一手合队？',start:()=>e.setup('a2 c3 e4 e8','e7 c7 b4 c4','c2')}
};
const moveKey=m=>e.coord(m.from)+'→'+e.coord(m.to);
function compare(s,m){
 const stay=e.advance(s,m),change=e.advance(s,m,true),a=new Set(e.all(stay).map(moveKey)),b=new Set(e.all(change).map(moveKey));
 return {stay:a.size,change:b.size,add:[...b].filter(x=>!a.has(x)),loss:[...a].filter(x=>!b.has(x))};
}
function session(id='full'){if(!Object.hasOwn(scenarios,id))throw Error('未知开局');
 return {id,positions:[scenarios[id].start()],actions:[],times:[],results:[null]};
}
function judged(history,state){
 const positionKey=e.key(state);
 let appearances=1;
 for(const old of history)if(e.key(old)===positionKey)appearances++;
 return e.outcome(state,appearances);
}
function analyzeChoice(g,move,shift){
 const origin=g.positions.at(-1);
 if(g.results.at(-1)||shift&&!origin.rights[origin.turn-1])throw Error('该选择当前不可用');
 const legal=e.moves(origin,move.from).find(m=>m.to===move.to);
 if(!legal)throw Error('候选着无效');
 const next=e.advance(origin,legal,shift);
 const end=judged(g.positions,next);
 const result={next,end,tested:0,wins:[]};
 if(end)return result;
 const branchHistory=[...g.positions,next];
 for(const reply of e.all(next)){
  const wins=[];
  for(const moveMark of next.rights[next.turn-1]?[false,true]:[false]){
   result.tested++;
   const after=e.advance(next,reply,moveMark);
   const verdict=judged(branchHistory,after);
   if(verdict?.winner===next.turn)wins.push({shift:moveMark,why:verdict.why});
  }
  if(wins.length)result.wins.push({...reply,choices:wins});
 }
 return result;
}
function apply(g,from,to,shift,elapsed=0){
 const i=g.actions.length,s=g.positions[i];
 if(g.results[i])throw Error('终局后不能续着');
 if(!Number.isInteger(from)||from<0||from>63||!Number.isInteger(to)||to<0||to>63||typeof shift!=='boolean')throw Error('坐标或移标字段无效');
 if(!Number.isSafeInteger(elapsed)||elapsed<0)throw Error('用时无效');
 const m=e.moves(s,from).find(m=>m.to===to);
 if(!m||shift&&!s.rights[s.turn-1])throw Error('非法走法或已无移标权');
 const t=e.advance(s,m,shift),end=judged(g.positions,t);
 g.actions.push({from,to,shift});g.positions.push(t);g.times.push(elapsed);g.results.push(end);
}
function pack(g){return {format:'muster-lines/1',scenario:g.id,initial:g.positions[0],moves:g.actions.map((m,i)=>({from:e.coord(m.from),to:e.coord(m.to),shift:m.shift,ms:g.times[i]})),final:g.positions.at(-1),outcome:g.results.at(-1)}}
function same(s,raw){return raw&&Array.isArray(raw.board)&&raw.board.length===64&&s.board.every((x,i)=>x===raw.board[i])&&raw.turn===s.turn&&raw.mark===s.mark&&Array.isArray(raw.rights)&&raw.rights.length===2&&s.rights.every((x,i)=>x===raw.rights[i])}
function unpack(raw){
 if(!raw||raw.format!=='muster-lines/1'||!Array.isArray(raw.moves)||raw.moves.length>10000)throw Error('棋谱格式或长度无效');
 const g=session(raw.scenario);if(!same(g.positions[0],raw.initial))throw Error('起始盘面与开局不符');
 for(const [i,m] of raw.moves.entries()){
  try{if(!m||!(/^[a-h][1-8]$/).test(m.from)||!(/^[a-h][1-8]$/).test(m.to))throw Error('坐标无效');apply(g,e.square(m.from),e.square(m.to),m.shift,m.ms??0)}
  catch(err){throw Error('第 '+(i+1)+' 手：'+err.message)}
 }
 if(!same(g.positions.at(-1),raw.final))throw Error('末局不符');
 const end=g.results.at(-1);if(end?raw.outcome?.winner!==end.winner||raw.outcome?.why!==end.why:raw.outcome!==null)throw Error('终局理由不符');
 return g;
}
function truncate(g,n){g.actions.length=n;g.times.length=n;g.positions.length=n+1;g.results.length=n+1}
function choose(g){
 const base=g.positions.at(-1),side=base.turn,seen=new Map();for(const state of g.positions){let k=e.key(state);seen.set(k,(seen.get(k)||0)+1)}
 function rank(s,ply){
  const a=e.groups(s,side),b=e.groups(s,3-side);
  if(a.length===1&&b.length===1)return 0;
  if(a.length===1)return 10000-ply;
  if(b.length===1)return -10000+ply;
  if((seen.get(e.key(s))||0)>=2)return 0;
  return null;
 }
 function spread(s,owner){
  const cells=[];for(let i=0;i<64;i++)if(s.board[i]===owner)cells.push(i);
  let dist=0;for(let i=0;i<cells.length;i++)for(let j=0;j<i;j++){
   const p=cells[i],q=cells[j];dist+=Math.max(Math.abs(p%8-q%8),Math.abs((p>>3)-(q>>3)));
  }return dist/Math.max(1,cells.length*(cells.length-1)/2);
 }
 function score(s){const a=e.groups(s,side),b=e.groups(s,3-side);return 30*(b.length-a.length)+4*(a[0]-b[0])+10*(spread(s,3-side)-spread(s,side))+Number(s.rights[side-1])-Number(s.rights[2-side])}
 let best=null,value=-Infinity;
 for(const m of e.all(base))for(const shift of base.rights[side-1]?[false,true]:[false]){
  let s=e.advance(base,m,shift),v=rank(s,1);
  if(v===null){
   const replies=e.all(s);v=replies.length?Infinity:9999;
   outer:for(const r of replies)for(const rs of s.rights[s.turn-1]?[false,true]:[false]){
    const t=e.advance(s,r,rs);let n=rank(t,2);if(n===null)n=e.all(t).length?score(t):-9998;
    v=Math.min(v,n);if(v<=value)break outer;
   }
  }
  if(v>value){value=v;best={...m,shift}}
 }
 return best;
}
const api={scenarios,session,apply,moveKey,compare,analyzeChoice,choose,pack,unpack,truncate};
global.Harbor=api;if(typeof module!=='undefined')module.exports=api;
})(globalThis);
