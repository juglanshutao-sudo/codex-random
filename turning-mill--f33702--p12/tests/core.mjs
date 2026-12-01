import assert from "node:assert/strict";
import {challenges,legal,play,lines,mills,position,positionKey,bot,count,replay,record} from "../engine.mjs";
const open=challenges[0].start();
const wins=legal(open).filter(a=>play(open,a).newMills.includes(12));
assert.deepEqual(wins,[{type:"spin",ring:1,dir:1}]);
assert.equal(legal(open).filter(a=>a.type==="move").some(a=>play(open,a).pending),false);
const turned=play(open,wins[0]);
assert.deepEqual(turned.newMills,[12]);
assert.equal(turned.player,0);
assert.deepEqual(turned.tokens,[0,1]);
assert.deepEqual(lines[12],[1,9,17]);
const taken=play(turned,legal(turned)[0]);
assert.equal(taken.player,1);
assert.equal(count(taken,1),5);
assert.deepEqual(replay(record("north",2,[wins[0],legal(turned)[0]])),taken);
console.log("PASS North Gate: only Middle clockwise closes north; zero ordinary mills; one token, one legal capture, exact replay.");
import fs from "node:fs";
import {fresh,neighbors,rotated,targets,actionKey} from "../engine.mjs";

const coordinates="a7 d7 g7 g4 g1 d1 a1 a4 b6 d6 f6 f4 f2 d2 b2 b4 c5 d5 e5 e4 e3 d3 c3 c4".split(" ");
const millNames=["a7 d7 g7","g7 g4 g1","g1 d1 a1","a1 a4 a7","b6 d6 f6","f6 f4 f2","f2 d2 b2","b2 b4 b6","c5 d5 e5","e5 e4 e3","e3 d3 c3","c3 c4 c5","d7 d6 d5","g4 f4 e4","d1 d2 d3","a4 b4 c4"];
const canonical=millNames.map(line=>line.split(" ").map(k=>coordinates.indexOf(k)));
const oracle=(board,p)=>canonical.filter(triple=>triple.every(n=>board[n]===p));
for(let n=0;n<24;n++) {
  const adjacent=new Set();
  for(const line of canonical){const k=line.indexOf(n);if(k>=0){if(k>0)adjacent.add(line[k-1]);if(k<2)adjacent.add(line[k+1]);}}
  assert.deepEqual(new Set(neighbors[n]),adjacent);
}
for(const line of canonical) assert.deepEqual(mills(position(line).board,0).length,1);
for(const c of challenges){
  let s=c.start();
  const closures=legal(s).filter(a=>a.type==="spin" && (c.double?play(s,a).newMills.length>=2:play(s,a).newMills.includes(c.target)));
  assert.equal(closures.length,1);
  const n=play(s,closures[0]);
  assert.equal(n.pending,true);
  if(c.id==="twin") assert.deepEqual(oracle(n.board,0),[[1,9,17],[3,11,19]]);
  if(c.id==="guard"){assert.deepEqual(targets(n),[11]);assert.throws(()=>play(n,{type:"take",to:1}));}
  const t=play(n,legal(n)[0]);
  assert.equal(count(s,1)-count(t,1),1);assert.equal(t.pending,false);
  assert.deepEqual(rotated(rotated(s.board,closures[0].ring,1),closures[0].ring,-1),s.board);
}
const guardAll=position([7,15,22,18,13],[0,1,2],[0,0],[1,0]);
const closed=play(guardAll,{type:"spin",ring:2,dir:1});
assert.deepEqual(targets(closed),[0,1,2]);
assert.deepEqual(play(closed,{type:"take",to:0}).result,{winner:0,reason:"Two stones left"});

// With a cinder stone already blocking the destination, a spin can hand
// cinder a mill. Only the acting side receives capture rights.
const gift=position([4,6,14,20],[1,8,17,19],[0,0],[1,0]);
const donated=play(gift,{type:"spin",ring:1,dir:1});
assert.equal(oracle(donated.board,1).length,1);
assert.equal(donated.pending,false);
assert.equal(donated.player,1);
const fixed=position([0,1,2,5],[8,13,19,22]);
assert.equal(play(fixed,{type:"move",from:5,to:4}).pending,false);
const fly=position([0,1,5],[8,12,16,21],[0,0],[0,0]);
assert.ok(legal(fly).some(a=>a.type==="move"&&a.from===5&&a.to===16+6));
const ringOnly=position([0,2,4,6],[1,3,5,7,10],[0,0],[1,1]);
assert.ok(legal(ringOnly).every(a=>a.type==="spin"));
assert.ok(legal({...ringOnly,tokens:[0,1]}).length===0);
const blockade=position([0,2,4,6],[1,3,5,15,10],[0,0],[0,0],1);
assert.deepEqual(play(blockade,{type:"move",from:15,to:7}).result,{winner:1,reason:"No legal action"});

const cycle=position([0,4,10,16],[6,12,18,22],[0,0],[0,0]);
const round=[[0,1],[12,13],[1,0],[13,12]].map(([from,to])=>({type:"move",from,to}));
let repeated=cycle;
for(const a of [...round,...round]) repeated=play(repeated,a);
assert.deepEqual(repeated.result,{winner:null,reason:"Threefold repetition"});
assert.deepEqual(play({...cycle,quiet:79},round[0]).result,{winner:null,reason:"80 quiet turns"});
assert.notEqual(positionKey(cycle),positionKey({...cycle,tokens:[1,0]}));
assert.throws(()=>play(fresh(),{type:"spin",ring:0,dir:1}));
assert.throws(()=>replay(record("north",0,[{type:"take",to:1}])));

const root=new URL("../evidence/match-556.json",import.meta.url);
let game=fresh(), gameActions=[];
while(!game.result && gameActions.length<250) {
  const a=bot(game,556);
  assert.ok(legal(game).some(l=>actionKey(l)===actionKey(a)));
  const next=play(game,a);
  for(const side of [0,1]) {
    assert.ok(count(next,side)+next.hand[side]<=9);
    assert.equal(oracle(next.board,side).length,mills(next.board,side).length);
  }
  game=next;gameActions.push(a);
}
assert.ok(game.result);
const sample=record("match",556,gameActions);
assert.deepEqual(replay(sample),game);
if(process.argv.includes("--write-sample")) fs.writeFileSync(root,JSON.stringify(sample,null,2)+"\n");
else assert.deepEqual(JSON.parse(fs.readFileSync(root)),sample);
console.log("PASS independent algebraic board map, protected/all-protected, opponent mill, unchanged mill, flight, blockade, repetition and quiet draw.");
console.log("PASS all 3 studies with unique successful rotations. Seed 556: "+game.turns+" turns, "+gameActions.length+" actions, "+JSON.stringify(game.result)+", exact full replay.");
import {studyProof} from "../engine.mjs";
for(const c of challenges) {
  const analysis=studyProof(c.id);
  assert.equal(analysis.rotations.length,6);
  assert.equal(analysis.rotations.filter(v=>v.meetsGoal).length,1);
  assert.ok(analysis.slideCount>0);
}
assert.equal(studyProof("north").millFormingSlides,0);
assert.deepEqual(studyProof("guard").rotations.find(v=>v.meetsGoal).targets,[11]);
console.log("PASS computed study explanations: 18 counterfactual ring turns plus ordinary move baselines.");
