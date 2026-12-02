import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {gzipSync} from 'node:zlib';
import {apply,moves,trace,same} from '../src/engine.mjs';
const cfg={strands:4,max:6,insert:true}, letters=[1,-1,2,-2,3,-3];
const reduce=w=>{const r=[]; for(const x of w) if(r.at(-1)===-x) r.pop(); else r.push(x);return r;};
const inverse=w=>w.slice().reverse().map(x=>-x);
// Successively substitute the standard Artin images on the free generators.
function action(word){
  let imgs=[[1],[2],[3],[4]];
  for(const g of word){
    const i=Math.abs(g), sub=Array.from({length:4},(_,j)=>[j+1]);
    sub[i-1]=g>0?[i,i+1,-i]:[i+1];
    sub[i]=g>0?[i]:[-i-1,i,i+1];
    imgs=imgs.map(w=>reduce(w.flatMap(x=>x>0?sub[x-1]:inverse(sub[-x-1]))));
  }
  return imgs;
}
const actions=new Map();
function oracle(w){const k=w.join(','); if(!actions.has(k)) actions.set(k,action(w));return actions.get(k);}
const perms=w=>w.reduce((p,g)=>{let i=Math.abs(g)-1;[p[i],p[i+1]]=[p[i+1],p[i]];return p;},[1,2,3,4]);
const templates=[];
for(const a of letters){
  templates.push(['cancel',[a,-a]]);
  for(const b of letters){
    if(Math.abs(a)*Math.abs(b)===3) templates.push(['commute',[a,b]]);
    if([[1,2],[2,1],[2,3],[3,2],[-1,-2],[-2,-1],[-2,-3],[-3,-2]].some(t=>same(t,[a,b]))) templates.push(['slide',[a,b,a]]);
  }
}
const counts={slide:0,cancel:0,insert:0,commute:0},byLength=[];
const key=m=>[m.at,m.rule,m.gen??0].join(':');
const rows=['word,slides,cancels,inserts,swaps,oracle_matches'];
let words=[[]];
for(let n=0;n<=4;n++){
  byLength.push(words.length);
  for(const w of words){
    const expect=[];
    for(let i=0;i<=w.length;i++){
      for(const g of letters) expect.push({at:i,rule:'insert',gen:g});
      for(const [rule,p] of templates) if(same(p,w.slice(i,i+p.length))) expect.push({at:i,rule});
    }
    const actual=moves(cfg,w);
    assert.deepEqual(actual.map(key).sort(),expect.map(key).sort());
    for(const m of actual){const next=apply(cfg,w,m);assert.deepEqual(oracle(w),oracle(next));counts[m.rule]++;}
    const totals=['slide','cancel','insert','commute'].map(rule=>actual.filter(m=>m.rule===rule).length);
    rows.push([w.join(' '),...totals,actual.length].join(','));
  }
  words=words.flatMap(w=>letters.map(a=>[...w,a]));
}
assert.deepEqual(perms([1,1]),perms([]));assert.notDeepEqual(action([1,1]),action([]));
for(const [w,m] of [[[1,-2,1],{rule:'slide',at:0}],[[1,3,1],{rule:'slide',at:0}],[[1,2],{rule:'commute',at:0}], [[],{rule:'insert',at:-1,gen:1}], [[1,1],{rule:'cancel',at:0}]]){
  assert.throws(()=>apply(cfg,w,m));
}
assert.throws(()=>trace({...cfg,start:[1,-1],target:[],budget:0},[{rule:'cancel',at:0}]));
writeFileSync(new URL('../evidence/v0-words.csv.gz',import.meta.url),gzipSync(rows.join('\n')+'\n'));
console.log(JSON.stringify({wordCounts:byLength,legalTransitions:counts,independentImages:actions.size,counterexample:{word:[1,1],permutation:perms([1,1]),freeGroupImage:action([1,1])},assertions:'passed'},null,2));
