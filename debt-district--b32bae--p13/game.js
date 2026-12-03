"use strict";

const DistrictGame = (() => {
  const M = typeof module === "undefined" ? DistrictMath : require("./engine.js");
  const names = ["旧船坞","钟楼","鱼市场","东仓","盐栈","灯塔"];
  const levels = [
    {name:"锈桥码头", short:"第一笔欠款",type:"教学", hint:"船坞欠了一枚。点选旧船坞，从相邻的钟楼借入一枚。",n:3, edges:[[0,1],[1,2]],pos:[[23,62],[50,34],[77,56]],base:[0,1,0],goal:1,limit:6,tries:3},
    {name:"双桥集市", short:"拨款的去向",type:"拨款", hint:"同一枚拨款，落点决定能否兜住任意一笔提款。",n:4, edges:[[0,1],[0,2],[1,2],[1,3],[2,3]],pos:[[18,50],[45,24],[51,75],[80,47]],base:[0,0,0,1],grant:[1,3],goal:1,limit:9,tries:3},
    {name:"五街夜巡", short:"对手的难题",type:"守擂", hint:"守住至少两笔。对手会寻找破产布局，或选择参考解较长的一单。",n:5,edges:[[0,1],[1,2],[2,3],[3,4],[4,0],[0,2],[2,4]],pos:[[21,42],[46,23],[53,51],[74,72],[31,76]],base:[0,0,0,0,4],grant:[0,1,3,4],goal:2,limit:12,tries:3},
    {name:"海湾清算",short:"寻找破产单",type:"出题",hint:"换你提款。把两笔支出分给任意街区，找出一张无法偿还的账单。",n:6,edges:[[0,1],[1,2],[2,0],[2,3],[3,4],[4,5],[5,3]],pos:[[16,62],[29,24],[41,62],[61,40],[78,69],[83,26]],base:[2,0,0,0,0,0],goal:2,limit:0,tries:3},
  ].map(level=>({...level,graph:M.adjacency(level.n,level.edges)}));
  const zero=n=>Array(n).fill(0);
  function initial() {return openLevel({cleared:[]},0);}
  function openLevel(s,l,attempt=1) {
    const def=levels[l];
    const state={l,attempt,cleared:[...s.cleared],phase:l===0?"play":l===3?"attack":"plan",
      grant:def.grant?.[0]??null,k:def.goal,take:zero(def.n),selected:0,history:[],outcome:""};
    if (l===0) state.take=[1,0,0];
    return state;
  }
  function funded(s) {
    return levels[s.l].base.map((v,i)=>v+Number(s.grant===i));
  }
  function start(s) {return funded(s).map((v,i)=>v-s.take[i]);}
  function balance(s) {
    return s.history.reduce((b,[i,sign])=>M.move(levels[s.l].graph,b,i,sign),start(s));
  }
  function finish(s,outcome) {
    s.phase="result"; s.outcome=outcome;
    if ((outcome==="held"||outcome==="found")&&!s.cleared.includes(s.l)) s.cleared.push(s.l);
    return s;
  }
  function worst(rows) {
    return rows.find(r=>!r.proof.ok) ?? rows.reduce((a,b)=>a.route.length>=b.route.length?a:b);
  }
  function afterMove(s) {
    if (balance(s).every(v=>v>=0)) return finish(s,"held");
    if (s.history.length>=levels[s.l].limit) return finish(s,"timeout");
    return s;
  }
  // Reopening a saved shift uses exactly the same command validation as play.
  function apply(state, event) {
    if (!Array.isArray(event)||event.length>3) throw Error("无效操作格式");
    const [op,x,y]=event;
    const s={...state,take:[...state.take],history:[...state.history],cleared:[...state.cleared]};
    const def=levels[s.l], vertex=Number.isInteger(x)&&x>=0&&x<def.n;
    if (op==="level"&&Number.isInteger(x)&&levels[x]) return openLevel(s,x);
    if (op==="retry"&&s.phase==="result") return openLevel(s,s.l,s.attempt>=def.tries||["held","found"].includes(s.outcome)?1:s.attempt+1);
    if (op==="select"&&vertex) {s.selected=x;return s;}
    if (op==="grant"&&s.phase==="plan"&&def.grant.includes(x)) {s.grant=x;return s;}
    if (op==="forecast"&&s.phase==="plan"&&Number.isInteger(x)&&x>=def.goal&&x<=def.goal+1) {s.k=x;return s;}
    if (op==="dispatch"&&s.phase==="plan") {
      const chosen=worst(M.coverage(def.graph,funded(s),s.k));
      s.take=chosen.take; s.phase="play";
      const firstDebt=chosen.start.findIndex(v=>v<0);
      s.selected=firstDebt<0?0:firstDebt;
      return afterMove(s);
    }
    if (op==="move"&&s.phase==="play"&&vertex&&[1,-1].includes(y)) {s.selected=x;s.history.push([x,y]);return afterMove(s);}
    if (op==="undo"&&s.history.length&&s.l!==3&&(s.phase==="play"||s.phase==="result")) {s.history.pop();s.phase="play";s.outcome="";return s;}
    if (op==="prove"&&s.phase==="play"&&!M.solve(def.graph,balance(s)).ok) return finish(s,"bankrupt");
    if (op==="take"&&s.phase==="attack"&&vertex&&M.total(s.take)<def.goal) {s.selected=x;s.take[x]++;return s;}
    if (op==="remove"&&s.phase==="attack"&&vertex&&s.take[x]>0) {s.selected=x;s.take[x]--;return s;}
    if (op==="judge"&&s.phase==="attack"&&M.total(s.take)===def.goal) return finish(s,M.solve(def.graph,start(s)).ok?"escaped":"found");
    throw Error("该操作与关卡状态不符");
  }
  function replay(record) {
    if (!record||record.format!=="debt-district/1"||!Array.isArray(record.events)||record.events.length>20000) throw Error("请选择有效的街区存档（最多 20000 条操作）");
    return record.events.reduce(apply,initial());
  }
  return {levels,names,initial,apply,replay,start,balance,funded,worst};
})();
if (typeof module !== "undefined") module.exports=DistrictGame;
