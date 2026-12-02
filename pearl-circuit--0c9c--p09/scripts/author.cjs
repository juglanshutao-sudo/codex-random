/* Grow a cycle by flipping unit squares; mine clues, remove redundancy, enumerate. */
const {model,solve,dirs,masksFor}=require('../engine.js');
const fs=require('node:fs');
let seed=0;
function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32;}
function shuffle(arr){for(let k=arr.length-1;k>0;k--){const j=Math.floor(rand()*(k+1));[arr[k],arr[j]]=[arr[j],arr[k]];}return arr;}
function attempt(n,seedValue,density){
  seed=seedValue;
  const empty='.'.repeat(n*n), g=model(n,empty), used=new Set();
  const edge=(a,b)=>Math.min(a,b)*100+Math.max(a,b);
  for(const [a,b,i] of g.edges){
    const r=Math.floor(a/n),c=a%n;
    if(i===1&&(r===0||r===n-1)||i===2&&(c===0||c===n-1))used.add(edge(a,b));
  }
  for(let t=0;t<5*n*n;t++){
    const a=Math.floor(rand()*(n-1))*n+Math.floor(rand()*(n-1));
    const vs=[a,a+1,a+n+1,a+n], es=vs.map((v,i)=>edge(v,vs[(i+1)%4]));
    const on=es.filter(e=>used.has(e)).length;
    if(on!==1&&on!==3)continue;
    if(on===1&&vs.some((v,i)=>!used.has(es[i])&&!used.has(es[(i+3)%4])&&g.neighbors[v].some(b=>b>=0&&used.has(edge(v,b)))))continue;
    for(const e of es)if(used.has(e))used.delete(e);else used.add(e);
  }
  const masks=masksFor(g,g.edges.map(([a,b])=>Number(used.has(edge(a,b)))));
  const isStraight=m=>m===5||m===10, clues=Array(n*n).fill('.');
  for(let v=0;v<masks.length;v++){
    const m=masks[v];if(!m)continue;
    const ns=g.neighbors[v].filter((_,i)=>m&dirs[i]).map(b=>masks[b]);
    if(!isStraight(m)&&ns.every(isStraight))clues[v]='B';
    if(isStraight(m)&&ns.some(x=>!isStraight(x)))clues[v]='W';
  }
  if(!clues.includes('B')||!clues.includes('W')||solve(model(n,clues)).solutions.length!==1)return;
  for(const v of shuffle(clues.map((_,i)=>i))){
    if(clues[v]==='.'||rand()<density)continue;
    const old=clues[v];clues[v]='.';
    if(solve(model(n,clues)).solutions.length!==1)clues[v]=old;
  }
  if(clues.filter(x=>x==='B').length<2||clues.filter(x=>x==='W').length<2)return;
  const test=solve(model(n,clues));
  return {n,clues:clues.join(''),seed:seedValue,branches:test.branches};
}
const briefs=[[5,.45,'Estuary', 'Gentle'],[5,.24,'Salt meadow','Gentle'],[6,.22,'Ebb tide','Moderate'],[6,.12,'Moon pool','Moderate'],[7,.03,'Breakwater','Deep'],[7,0,'Soundings','Deep']];
const levels=[];
for(let i=0;i<briefs.length;i++){
  const [n,density,title,tier]=briefs[i];let best;
  for(let s=1001+300*i;s<1301+300*i;s++){
    const p=attempt(n,s,density);if(!p)continue;
    if(!best||p.branches>best.branches)best=p;
    if(best.branches>=(i<2?0:i<4?2:9))break;
  }
  if(!best)throw Error('No unique board: '+title);
  levels.push({...best,title,tier});
}
fs.writeFileSync(require('node:path').join(__dirname,'../levels.js'),'globalThis.PEARL_LEVELS = '+JSON.stringify(levels,null,2)+';\n');
console.log(levels);
