import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {W,H,LIMIT,pos,name,leaps,solve,start,record,validate,apply,scenarios,goal} from '../engine.mjs';
const jump=c=>({type:'jump',to:pos(c)}),place=c=>({type:'place',to:pos(c)});
const certs=[['F2','F5','I5'],['C2','E2','G2','I4'],['H1','E1','C1','A1'],['B2','E2','E4','G4','I2']];
function inspectSingle(ball,bridges) {
  const moves=[];
  for(let end=0;end<W*H;end++) {
    const dx=end%W-ball%W,dy=Math.floor(end/W)-Math.floor(ball/W);
    const d=Math.max(Math.abs(dx),Math.abs(dy));if(d<2||bridges.includes(end))continue;
    if(dx!==0&&dy!==0&&Math.abs(dx)!==Math.abs(dy))continue;
    const stride=Math.sign(dx)+W*Math.sign(dy),mid=Array.from({length:d-1},(_,i)=>ball+(i+1)*stride);
    if(mid.every(p=>bridges.includes(p)))moves.push(end);
  }
  return moves;
}
const details=[];
for(const [i,cfg] of scenarios.slice(0,-1).entries()) {
  const initial=start(cfg.id),cert=certs[i],solutions=solve(initial.ball,initial.bridges,initial.team);
  assert.deepEqual(solutions.map(h=>name(h.to)),cert);
  const route=validate(record(cfg.id,cert.map(jump)));
  assert.equal(route.at(-1).result,cfg.team);
  for(const [step,state] of route.entries()) {
    assert.deepEqual(leaps(state.ball,state.bridges).map(h=>h.to).sort((a,b)=>a-b),inspectSingle(state.ball,state.bridges));
    if(step)assert.equal(route[step-1].bridges.length-state.bridges.length,solutions[step-1].over.length);
  }
  details.push({chapter:cfg.id,route:cert,removed:solutions.map(h=>h.over.map(name)),result:route.at(-1).result});
}
const first=start('switchback'),after=apply(first,jump('F2'));
assert.equal(after.bridges.includes(pos('E3')),false);
assert.throws(()=>apply(after,jump('D4')));
assert.throws(()=>apply(first,jump('E3')));
assert.throws(()=>apply(first,place('B2')));
assert.equal(apply(first,jump('B6')).result,'miss');
assert.equal(solve(pos('E4'),[], 'east'),null);
const rec=JSON.parse(readFileSync(new URL('../examples/derby.json',import.meta.url)));
const frames=validate(rec);
assert.equal(frames[3].team,'east');assert.equal(frames[4].team,'west');
assert.equal(frames.at(-1).result,'east');assert.equal(frames.at(-1).turn,5);
const opening=start('duel');
for(const bad of [place('A3'),place('I3'),place('E4'),{type:'stop'},{type:'place',to:NaN},{type:'jump',to:99},null,{type:'place',to:2,extra:1}])
  assert.throws(()=>apply(opening,bad));
assert.throws(()=>apply(frames[1],place('F4')));assert.throws(()=>apply(frames[3],place('H2')));
assert.throws(()=>apply(frames.at(-1),{type:'stop'}));
assert.equal(apply({...opening,ball:pos('C3'),bridges:[pos('B3')]},jump('A3')).result,'west');
assert.deepEqual(leaps(pos('H2'),[pos('I2')]),[]);
let draw=opening;
for(let p=0;p<W*H&&!draw.result;p++)if(!goal(p)&&p!==opening.ball)draw=apply(draw,{type:'place',to:p});
assert.equal(draw.turn,LIMIT);assert.equal(draw.result,'draw');
for(const bad of [null,{},record('missing'),record('duel',[...Array(161)]),record('duel',[jump('I4')])])assert.throws(()=>validate(bad));
console.log(JSON.stringify({chapters:details,duel:frames.map(s=>[s.turn,s.team,name(s.ball),s.result]),turnLimit:draw.result,checks:'passed'},null,2));
