/* All masks use A-F from low to high bit, in two rows ABC / DEF. */
(function (root) {
"use strict";
const tickets = Array.from({length:64}, (_,i)=>i);
const edges = tickets.flatMap(a=>[0,1,2,3,4,5].filter(i=>!(a & (1<<i))).map(i=>[a,a^(1<<i)]));
const reserves=[[18,21,29,49,10,15,52],[9,24,26,34,35,54,58],[17,22,37,40,42,48,55],[8,28,36,44,45,56,59]];
const fieldEdges=reserves.map(deck=>edges.filter(([a,b])=>!deck.includes(a)&&!deck.includes(b)));
const marks = "ABCDEF";
const has = (m,i)=>Boolean(m & (1<<i));
const patterns = {
  rail:[[0,1],[1,2],[3,4],[4,5]],
  rung:[[0,3],[1,4],[2,5]],
  mirror:[[0,2],[3,5]],
};
function paired(m,type) {
  return patterns[type].filter(([a,b])=>has(m,a)&&has(m,b));
}
function row(m,i) { return [i,i+1,i+2].filter(x=>has(m,x)).length; }
function facts(m) {
  const top=row(m,0), bottom=row(m,3), h=paired(m,"rail"), v=paired(m,"rung"), s=paired(m,"mirror");
  return {top,bottom,h,v,s};
}
const names = pairs=>pairs.length ? pairs.map(p=>p.map(i=>marks[i]).join("")).join("、") : "无";
const horizontal = f=>"横邻 "+names(f.h);
const vertical = f=>"上下对孔 "+names(f.v);
const mirrored = f=>"同排两端 "+names(f.s);
const counts = f=>`上排 ${f.top} 孔，下排 ${f.bottom} 孔`;
const rules = {
  H:["并排","同一排至少有一对左右紧邻的孔。", f=>f.h.length>0,horizontal],
  V:["对座","至少一列上下两孔都打了。",f=>f.v.length>0,vertical],
  M:["靠窗","至少一排的左右两端都打了孔。",f=>f.s.length>0,mirrored],
  T:["上行单数","上排的孔数是奇数。",f=>f.top%2===1,counts],
  B:["下行单数","下排的孔数是奇数。",f=>f.bottom%2===1,counts],
  X:["双线单数","上下两排的孔数各为奇数。",f=>f.top%2===1 && f.bottom%2===1,counts],
  K:["三孔起验","全票至少有三个孔。",f=>f.top+f.bottom>=3, f=>"合计 "+(f.top+f.bottom)+" 孔"],
  J:["转乘","既有横向紧邻孔，又有上下对孔。",f=>f.h.length>0 && f.v.length>0,f=>horizontal(f)+"，"+vertical(f)],
  E:["接边","至少有一对横向或上下紧邻孔。",f=>f.h.length+f.v.length>0,f=>horizontal(f)+"，"+vertical(f)],
  U:["单线即通","上排或下排的孔数为奇数，两排皆奇也可。",f=>Boolean(f.top%2 || f.bottom%2),counts],
  N:["隔座","至少一排有两个相隔一席的孔。",f=>f.s.length>0,mirrored],
  D:["联排","至少一排含一对孔，横向距离正好一格。",f=>f.h.length>0,horizontal],
};
const chapters=[
  ["邻座来信","HV"],["一扇隔窗","MT"],["换线口","HVMK"],["两排夜客","TBUXK"],["边线交会","HVMEJND"],["最后的联运站","HVMTBXKJEUND"]
];
const code=(id,a,b)=>Number(rules[id][2](facts(a)))*2+Number(rules[id][2](facts(b)));
const table=Object.fromEntries(Object.keys(rules).map(k=>[k,tickets.map(m=>Number(rules[k][2](facts(m)))).join("")]));
const validInt=(n,min,max)=>Number.isInteger(n)&&n>=min&&n<=max;
function shuffled(list,seed) {
  const out=list.slice(); let n=seed>>>0;
  for(let i=out.length-1;i>0;i--) {
    n=(Math.imul(n,1664525)+1013904223)>>>0;
    const j=Math.floor(n/4294967296*(i+1)); [out[i],out[j]]=[out[j],out[i]];
  }
  return out;
}
function classes(ids) {
  const groups=new Map();
  for(const id of ids) {const t=table[id]; if(!groups.has(t))groups.set(t,[]);groups.get(t).push(id);}
  return [...groups.values()];
}
const edgePredictions=new Map();
function partition(ids,a,b){
  let signatures=edgePredictions.get(a*64+b);
  if(!signatures){signatures=Object.fromEntries(Object.keys(rules).map(k=>[k,code(k,a,b)]));edgePredictions.set(a*64+b,signatures);}
  const groups=[[],[],[],[]];
  ids.forEach(id=>groups[signatures[id]].push(id));
  return groups;
}
const cache=new Map();
function optimal(ids,field=-1) {
  const key=field+":"+ids.join("");
  if(cache.has(key))return cache.get(key);
  let depth=ids.length>1 ? Infinity : 0, pair=null;
  if(depth)for(const [a,b] of (field===-1?edges:fieldEdges[field])) {
    const groups=partition(ids,a,b).filter(x=>x.length);
    if(groups.length===1)continue;
    const d=1+Math.max(...groups.map(g=>optimal(g,field).depth));
    if(d<depth){depth=d;pair=[a,b];}
    if(depth===1)break;
  }
  const result={depth,pair};cache.set(key,result);return result;
}
function initial(chapter,seed,legacy=false){
  if(!validInt(chapter,0,chapters.length-1)||!validInt(seed,0,999999))throw Error("班次须为 1–6，种子须为 0–999999 的整数。");
  const groups=classes(chapters[chapter][1]), ids=groups.map(g=>g[0]);
  const deck=shuffled(tickets,seed+37*chapter);
  const field=legacy?-1:(seed+chapter)%reserves.length;
  const shared=y=>deck.find(m=>(legacy || !reserves[field].includes(m))&&ids.every(id=>Number(table[id][m])===y));
  const open=[shared(0),shared(1)];
  const key=shuffled(ids,Math.imul(seed+1,2654435761)+chapter)[0];
  return {chapter,seed,field,open,key,groups,budget:optimal(ids,field).depth,log:[],choice:null,answers:null};
}
function create(chapter,seed){return initial(chapter,seed);}
function available(s,a,b){return s.field===-1 || (!reserves[s.field].includes(a) && !reserves[s.field].includes(b));}
function strategy(ids,a,b,field){
  const groups=partition(ids,a,b).filter(g=>g.length);
  return {groups:groups.length, worst:Math.max(...groups.map(g=>g.length)), depth:Math.max(...groups.map(g=>optimal(g,field).depth))};
}
function openingPair(s){
  const ids=survivors(s), base=s.open[0];
  const choices=fieldEdges[s.field].map(([a,b])=>b===base?[b,a]:[a,b]);
  return choices.find(([a,b])=>a===base && partition(ids,a,b).filter(g=>g.length).length>1)
    || optimal(ids,s.field).pair || choices[0];
}
function survivors(s) {
  return s.groups.map(g=>g[0]).filter(id=>s.log.every(q=>code(id,q.a,q.b)===q.actual));
}
function query(s,a,b,prediction) {
  if(s.choice!==null || s.log.length>=s.budget)throw Error("查询已结束，请签发规程。");
  if(!validInt(a,0,63)||!validInt(b,0,63)||!validInt(prediction,0,3))throw Error("请补全两张票的预测。");
  const diff=a^b;if(!diff || (diff & (diff-1)))throw Error("两票必须恰好相差一个孔。");
  if(!available(s,a,b))throw Error("这次改孔会用到末班封存票，请选择另一个孔位。");
  if(s.log.some(q=>(q.a===a&&q.b===b)||(q.b===a&&q.a===b)))throw Error("这一对已验过，试验额度已保留。");
  const before=survivors(s),actual=code(s.key,a,b);
  s.log.push({a,b,prediction,actual,eliminated:before.filter(id=>code(id,a,b)!==actual)});
}
function sign(s,id) {
  if(s.choice!==null || !survivors(s).includes(id))throw Error("请选择仍符合记录的一组规程。");
  s.choice=id;
}
function passengers(s) {
  if(!s.choice)throw Error("请先签发规程。");
  const used=new Set([...s.open,...s.log.flatMap(q=>[q.a,q.b])]);
  const pool=shuffled(s.field===-1?tickets:reserves[s.field],s.seed+97*s.chapter+713).filter(m=>!used.has(m));
  const trio=[];
  function insert(pred){const m=pool.find(n=>!trio.includes(n)&&pred(n));if(m!==undefined)trio.push(m);}
  if(s.choice!==s.key)insert(m=>table[s.choice][m]!==table[s.key][m]);
  for(const value of ["0","1"])if(!trio.some(m=>table[s.key][m]===value))insert(m=>table[s.key][m]===value);
  while(trio.length<3)insert(()=>true);
  return shuffled(trio,s.seed+117);
}
function finish(s,answers){
  if(!s.choice || s.answers!==null || !Array.isArray(answers)||answers.length!==3||!answers.every(x=>x===0||x===1))throw Error("三张客票均需判定一次。");
  s.answers=[...answers];
}
function verdict(s) {
  const people=passengers(s),correct=people.map(m=>Number(table[s.key][m]));
  return {people,correct,win:s.choice===s.key && correct.every((x,i)=>x===s.answers?.[i])};
}
function save(s){return {version:2,chapter:s.chapter,seed:s.seed,log:s.log.map(q=>[q.a,q.b,q.prediction]),choice:s.choice,answers:s.answers};}
function replay(raw,version){
  if(!raw||raw.version!==version||!Array.isArray(raw.log)||raw.log.length>10)throw Error("存档版本或结构有误。");
  const s=initial(raw.chapter,raw.seed,version===1);
  raw.log.forEach(q=>{if(!Array.isArray(q)||q.length!==3)throw Error("记录损坏。");query(s,...q);});
  if(raw.choice!==null)sign(s,raw.choice);
  if(raw.answers!==null)finish(s,raw.answers);
  return s;
}
function restore(raw){return replay(raw,2);}
function legacyRecord(raw){return replay(raw,1);}
const api={tickets,edges,reserves,fieldEdges,available,strategy,openingPair,legacyRecord,marks,patterns,facts,rules,chapters,classes,table,partition,code,optimal,create,survivors,query,sign,passengers,finish,verdict,save,restore};
if(typeof module!=="undefined")module.exports=api;else root.Office=api;
})(globalThis);
