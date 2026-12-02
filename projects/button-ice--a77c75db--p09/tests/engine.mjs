import assert from 'node:assert/strict';
import {ICE,DT,fresh,simulate,score,sideToPlay,submit,nextEnd,decode,encode,chooseShot,matchOver} from '../game.mjs';

const stone=(id,team,x,y=0)=>({id,team,x,y});
const red=(id,x,y=0)=>stone(id,'red',x,y),blue=(id,x,y=0)=>stone(id,'blue',x,y);
const shot=(angle,power,spin=0)=>({angle,power,spin});
const near=(a,b,error)=>assert.ok(Math.abs(a-b)<error,`${a} / ${b}`);
const tee=ICE.tee;
assert.deepEqual(score([]),{team:null,points:0,ids:[]});
assert.deepEqual(score([red('a',tee+.1),red('b',tee+.6),blue('c',tee+.7)]),{team:'red',points:2,ids:['a','b']});
assert.equal(score([blue('a',tee+.3),red('b',tee-.3)]).points,0);
assert.deepEqual(score([red('a',tee),red('b',tee+.5),blue('c',tee-.5)]).ids,['a']);
assert.equal(score([blue('a',tee,ICE.house+ICE.stone)]).points,1);
assert.equal(score([blue('a',tee,ICE.house+ICE.stone+.0001)]).points,0);
const draw=simulate([],'red',shot(0,42),'a',true);
near(draw.stones[0].x,ICE.launch+(2.8+42*.025)**2/2,.03);
assert.ok((2.8+100*.025)*DT<ICE.stone);
assert.deepEqual(draw.stones,simulate([],'red',shot(0,42),'a').stones);
assert.equal(simulate([],'red',shot(0,0),'a').removals[0].why,'投短');
assert.equal(simulate([],'red',shot(0,100),'a').removals[0].why,'后线');
assert.equal(simulate([],'red',shot(18,100),'a').removals[0].why,'边线');
const left=simulate([],'red',shot(0,42,-1),'a').stones[0],right=simulate([],'red',shot(0,42,1),'a').stones[0];
near(left.y,-right.y,1e-9);assert.ok(Math.abs(left.y)>.3);
const hit=simulate([blue('b',tee)],'red',shot(0,85),'r');
assert.deepEqual(hit.hits,['b/r']);assert.equal(score(hit.stones).team,'red');
const graze=simulate([blue('b',tee,.31)],'red',shot(0,75),'r',true);
assert.ok(graze.hits.length);
const chain=simulate([blue('b',tee),blue('c',tee+2*ICE.stone)],'red',shot(0,90),'r',true);
assert.ok(chain.hits.length>=2);
let maxOverlap=0;
for(const frame of [...graze.frames,...chain.frames]){
 for(let i=0;i<frame.length;i++)for(let j=i+1;j<frame.length;j++){
   maxOverlap=Math.max(maxOverlap,2*ICE.stone-Math.hypot(frame[i].x-frame[j].x,frame[i].y-frame[j].y));
 }
}
assert.ok(maxOverlap<.002);assert.ok(chain.ticks<1000);
const choices=[];
for (const [name,stones] of [['clean',[]],['takeout',[red('r',tee)]],['covered',[red('r',tee),blue('guard',5.8,.2)]],['protect',[blue('b',tee)]]]){
 const g={...fresh(),turn:3,stones};
 const c=chooseShot(g);assert.deepEqual(c,chooseShot(g));
 choices.push({name,tactic:c.label,candidates:c.count,shot:c.shot});
}
assert.ok(new Set(choices.map(c=>c.tactic)).size>=2);
let g=fresh();
const finishes=[];
for(let i=0;i<12;i++){
 if(g.turn===6)g=nextEnd(g);
 const s=sideToPlay(g)==='red'?shot([0,4,-6][Math.floor(i/2)%3],[42,46,64][Math.floor(i/2)%3]):chooseShot(g).shot;
 g=submit(g,s).next;
 assert.deepEqual(decode(encode(g)),g);
 if(g.turn===6)finishes.push(g.stones);
}
assert.ok(matchOver(g));assert.throws(()=>submit(g,shot(0,42)));
assert.equal(g.ends[1].hammer,g.ends[0].team==='red'?'blue':g.ends[0].team==='blue'?'red':g.ends[0].hammer);
let blank=fresh();for(let i=0;i<6;i++)blank=submit(blank,shot(0,0)).next;
assert.equal(blank.ends[0].points,0);assert.equal(nextEnd(blank).hammer,'blue');
assert.throws(()=>decode({...encode(g),ruleset:'unknown'}));
assert.throws(()=>decode({...encode(g),advanced:false}));
assert.throws(()=>decode({...encode(g),shots:[shot(0,101)]}));
console.log(JSON.stringify({scoring:'six hand-scored fixtures passed',physics:{drawX:draw.stones[0].x,chainContacts:chain.hits,maxObservedOverlap:maxOverlap},choices,ends:g.ends,finishes,archive:encode(g)},null,2));
