import assert from 'node:assert/strict';
import {initial,advance,adjudicate,settle,legal,landing,choose,encode,decode,replay,side} from '../engine.mjs';
const empty=()=>Array(36).fill(0);
let b=empty(); [7,8,9,10].forEach((i,j)=>b[i]=2*j+1);
assert.equal(adjudicate(b,'drop').winner,1);
[13,14,15,16].forEach((i,j)=>b[i]=2*j+2);
assert.deepEqual(adjudicate(b,'tilt').lines,[[7,8,9,10],[13,14,15,16]]);
assert.equal(adjudicate(b,'tilt').reason,'double');
// Alternate paired colors across rows; no window is monochrome.
const counters=[0,0];
const full=Array.from({length:36},(_,i)=>{
 const color=(Math.floor(i/6)+Math.floor((i%6)/2))%2;
 return 2*counters[color]++ +color+1;
});
assert.deepEqual(adjudicate(full,'tilt'),{winner:0,reason:'full',phase:'tilt',lines:[]});
const blocked=empty(); [0,6,12,18,24,30].forEach((i,j)=>blocked[i]=j+1);
assert.equal(landing(blocked,0,0),undefined);
assert.throws(()=>advance({...initial(),board:blocked,count:6},0));
let s=initial(); const history=[];
while(!s.outcome) {
 const l=choose(s,'club');
 assert.ok(legal(s).includes(l));
 const before=s.board.slice();
 const next=advance(s,l);
 assert.deepEqual(s.board,before);
 assert.equal(next.board.filter(Boolean).length,next.count);
 assert.deepEqual([...next.board.filter(Boolean)].sort((a,b)=>a-b),Array.from({length:next.count},(_,i)=>i+1));
 if(!next.outcome)assert.deepEqual(settle(next.board,next.gravity),next.board);
 s=next;history.push(l);
}
assert.throws(()=>advance(s,0));
const code=encode(history);assert.deepEqual(decode(code),history);assert.deepEqual(replay(history),s);
assert.throws(()=>decode('QF1-17'));assert.throws(()=>decode(code+'1'));
let illegal;
for(let i=0;i<1000 && !illegal;i++) {
 let t=initial(),moves=[];
 for(let j=0;j<30&&!t.outcome;j++) {
  const full=Array.from({length:6},(_,k)=>k).find(k=>!legal(t).includes(k));
  if(full!==undefined){illegal=[...moves,full];break;}
  const a=legal(t); const l=a[(i*13+j*j*7+j)%a.length];moves.push(l);t=advance(t,l);
 }
}
assert.ok(illegal);assert.throws(()=>decode(encode(illegal)));
let tactical=initial();tactical.board=empty();tactical.count=6;
[30,31,32].forEach((p,i)=>tactical.board[p]=2*i+1);
[24,25,26].forEach((p,i)=>tactical.board[p]=2*i+2);
const picked=advance(tactical,choose(tactical,'club'));
assert.equal(picked.outcome.winner,side(7));assert.equal(picked.outcome.phase,'drop');
console.log(JSON.stringify({match:code,plies:s.count,outcome:s.outcome,illegalReplay:encode(illegal)}));
