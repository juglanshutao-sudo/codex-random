'use strict';
const PAPER={A4:[297,210],Letter:[279.4,215.9]};
const mm=v=>Number(v.toFixed(3));
const make=(id,c,w=0,a=0)=>({id,c,kind:w?'band':'single',w,a});
function preset(key){
  const plain=key==='five';
  return {format:'sewing-stations/1',output:'single',length:210,head:plain?20:14,tail:plain?20:18,paper:'A4',origin:'head',stations:plain?[20,62.5,105,147.5,190].map((c,i)=>make(i+1,c)):[make(1,14),make(2,54,12,1),make(3,105,16,1),make(4,156,12,1),make(5,192)]};
}
function schema(p){
  const finite=(x,min,max)=>Number.isFinite(x)&&x>=min&&x<=max;
  return p && (p.output===undefined||['single','tiles'].includes(p.output)) && p.format==='sewing-stations/1' && finite(p.length,20,1000) && finite(p.head,0,1000) && finite(p.tail,0,1000) && Object.hasOwn(PAPER,p.paper) && ['head','tail'].includes(p.origin) && Array.isArray(p.stations) && p.stations.length>0 && p.stations.length<=40 && new Set(p.stations.map(s=>s?.id)).size===p.stations.length && p.stations.every(s=>s&&Number.isInteger(s.id)&&finite(s.id,1,1e6)&&finite(s.c,-2000,2000)&&['single','band'].includes(s.kind)&&finite(s.w,0,1000)&&finite(s.a,0,1000));
}
function holes(s){return s.kind==='single'?[s.c]:[mm(s.c-s.w/2-s.a),mm(s.c+s.w/2+s.a)];}
const fromOrigin=(p,x)=>mm(p.origin==='head'?x:p.length-x);
function inspect(p){
  const errors=[],positions=p.stations.flatMap(s=>holes(s).map(x=>({id:s.id,x}))).sort((a,b)=>a.x-b.x);
  if(p.head+p.tail>=p.length)errors.push('头尾余量占满书脊，请减小余量。');
  for(const s of p.stations){
    if(s.kind==='band'&&s.w<=0)errors.push('站 '+s.id+' 的布带宽度须大于 0 mm。');
    for(const x of holes(s))if(x<p.head||x>p.length-p.tail)errors.push('站 '+s.id+' 的 '+x+' mm 孔位超出书头起算的可用区 '+p.head+'–'+mm(p.length-p.tail)+' mm。');
  }
  const span=p.stations.map(s=>({id:s.id,v:holes(s)})).sort((a,b)=>a.v[0]-b.v[0]);
  for(let i=0;i<span.length;i++)for(let j=i+1;j<span.length;j++){
    if(span[j].v[0]>span[i].v.at(-1))break;
    errors.push('站 '+span[i].id+' 与站 '+span[j].id+' 的针孔或布带占位相交。');
  }
  const capacity=mm(PAPER[p.paper][0]-32);
  if(p.length>capacity&&p.output!=='tiles')errors.push(p.paper+' 横向单张可印 '+capacity+' mm，书脊超出 '+mm(p.length-capacity)+' mm。可切换「重叠拼接」或缩短书脊。');
  return {positions,errors,capacity};
}
if(typeof module!=='undefined')module.exports={PAPER,preset,schema,holes,fromOrigin,inspect,make};
// Adjacent pages share a 12 mm band. Two registration marks in that band identify a single physical coordinate.
function pagePlan(p){
  const capacity=mm(PAPER[p.paper][0]-32),overlap=12;
  if(p.length<=capacity||p.output!=='tiles')return [{lo:0,hi:p.length}];
  const count=Math.ceil((p.length-overlap)/(capacity-overlap)),step=(p.length-overlap)/count;
  return Array.from({length:count},(_,i)=>({lo:mm(i*step),hi:mm(i===count-1?p.length:(i+1)*step+overlap)}));
}
