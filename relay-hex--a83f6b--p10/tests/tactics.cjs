/* Offline reachable-position cohort. Run from the project directory. */
const fs=require('node:fs');
const assert=require('node:assert/strict');
const {resolve}=require('node:path');
const {choose}=require(resolve('match.js'));
const {position,play}=require(resolve('engine.js'));
const SEED=4471, SAMPLES=400;
let seed=SEED;
const random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/2**32);
const cells=Array.from({length:49},(_,i)=>1n<<BigInt(i));
const all=(1n<<49n)-1n;
const left=cells.reduce((mask,b,i)=>i%7===0?mask|b:mask,0n);
const right=left<<6n,top=127n,bottom=top<<42n;
// Fixed-geometry bitboard wavefront, independent of the production graph.
function connected(mask, side) {
  let wave=mask & (side===1?top:left), previous=-1n;
  const goal=side===1?bottom:right;
  while(wave!==previous) {
    if(wave&goal)return true;
    previous=wave;
    const east=wave&~right,west=wave&~left;
    wave |= mask & ((wave<<7n)|(wave>>7n)|(east<<1n)|(west>>1n)|(east>>6n)|(west<<6n));
  }
  return false;
}
function masks(s) {
  const result=[0n,0n,0n];
  s.board.forEach((v,i)=>{result[v]|=cells[i];});
  return result;
}
function wins(own,empty,side) {
  const winning=[];
  for(const i of empty)if(connected(own|cells[i],side))winning.push(i);
  return winning;
}
function certificate(own,other,side,empty,move) {
  const after=own|cells[move], remaining=empty.filter(i=>i!==move);
  // Two winning continuations are necessary. Then explicitly verify each
  // opponent reply, including its own possible victory, and save a witness.
  if(wins(after,remaining,side).length<2)return null;
  const replies=[];
  for(const reply of remaining) {
    if(connected(other|cells[reply],3-side))return null;
    const answer=remaining.find(i=>i!==reply && connected(after|cells[i],side));
    if(answer===undefined)return null;
    replies.push([reply,answer]);
  }
  return replies;
}
function sample() {
  const target=14+Math.floor(random()*15);
  let s=position();const moves=[];
  while(moves.length<target && !s.winner) {
    const empty=s.board.flatMap((v,i)=>v?[]:[i]);
    const i=empty[Math.floor(random()*empty.length)];
    moves.push(i);s=play(s,i);
  }
  return {s,moves};
}
const baselineRun=process.argv.includes('--baseline');
const baseline=baselineRun?null:JSON.parse(fs.readFileSync(resolve('evidence/tactics-v1.json'),'utf8'));
const cohort=[], totals={sampled:SAMPLES,nonterminal:0,withoutImmediateThreat:0,withFork:0,copperFork:0,mintFork:0,before:0,after:0,verifiedReplies:0};
for(let j=0;j<SAMPLES;j++) {
  const {s,moves}=sample();
  if(s.winner)continue;
  totals.nonterminal++;
  const m=masks(s), color=s.turn, empty=s.board.flatMap((v,i)=>v?[]:[i]);
  assert.equal(m[0]|m[1]|m[2],all);
  if(wins(m[1],empty,1).length || wins(m[2],empty,2).length)continue;
  totals.withoutImmediateThreat++;
  const options=empty.map(i=>[i,certificate(m[color],m[3-color],color,empty,i)]).filter(x=>x[1]);
  if(!options.length)continue;
  totals.withFork++;totals[color===1?'copperFork':'mintFork']++;
  const choice=choose(s);
  if(baselineRun){cohort.push({j,moves,choice});continue;}
  const old=baseline.cohort[cohort.length];
  assert.deepEqual([j,moves],[old.j,old.moves]);
  const certified=options.find(x=>x[0]===choice);
  const before=options.some(x=>x[0]===old.choice);
  if(before)totals.before++;
  assert.ok(certified,'missed forced win at sample '+j);
  totals.after++;totals.verifiedReplies+=certified[1].length;
  cohort.push({j,color,before:old.choice,after:choice,winningOptions:options.map(x=>x[0]),
               replies:certified[1]});
}
if(baselineRun)console.log(JSON.stringify({seed:SEED,samples:SAMPLES,cohort}));
else {
  assert.equal(cohort.length,baseline.cohort.length);
  assert.ok(totals.after>totals.before&&totals.mintFork&&totals.copperFork);
  console.log(JSON.stringify({seed:SEED,totals,cohort}));
}
