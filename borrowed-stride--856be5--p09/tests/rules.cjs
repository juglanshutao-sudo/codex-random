const assert=require("node:assert/strict");
const G=require("../engine.js");
const m=G.maps[0];
function check(name,fn){fn();console.log("PASS",name);}
check("B5 sprint hits B3 at second tile and cancels even the first tile",()=>{
  assert.deepEqual(G.route({...m,walls:[11]},21,0,"D"),{from:21,to:21,path:[21],blocked:true,obstacle:[1,2]});
});
check("opposite facing and blocked loan at flower lane opening",()=>{
  const a=G.play(m,G.initial(m),0),b=G.play(m,G.initial(m),1);
  assert.deepEqual(a.state.pos,[16,7]);assert.deepEqual(b.state.pos,[17,3]);
  assert.equal(b.receipt.forced.blocked,true);
});
check("forced arrival ends immediately; no extra choice may be appended",()=>{
  const state={...G.initial(m),pos:[21,18]};
  const result=G.play(m,state,0); // D4 + blue right-diagonal -> C5
  assert.deepEqual(result.state.end,{winner:1,why:"借步进站"});
  assert.throws(()=>G.play(m,result.state,1));
});
check("own arrival suppresses an otherwise winning forced reply",()=>{
  const r=G.play(m,{...G.initial(m),pos:[7,18]},0);
  assert.deepEqual(r.state.end,{winner:0,why:"自走进站"});
  assert.equal(r.receipt.forced,null);
});
check("a borrowed move is applied before the player's chosen move",()=>{
  const {state,history}=G.replay(m,[0,0]);
  assert.equal(history[1].own.from,7); // C2 after blue borrowed a right-diagonal
  assert.equal(history[1].own.blocked,true); // C3 is a wall
  assert.deepEqual(state.pos,[10,7]);
});
check("equal walking distance at final bell gives draw; unused card expires",()=>{
  const fixture={...m,deck:["HJ"],walls:[],goals:[0,24]};
  fixture.dist=fixture.goals.map(goal=>G.distances(fixture,goal));
  const r=G.play(fixture,{...G.initial(fixture),pos:[2,23]},0);
  assert.equal(r.receipt.forced,null);assert.deepEqual(r.state.end,{winner:-1,why:"末班钟响"});
});
check("out-of-range, non-integer choices and overlong transcript fail",()=>{
  for(const k of [2,-1,null,"0",NaN,0.5])assert.throws(()=>G.replay(m,[k]));
  assert.throws(()=>G.replay(m,Array(15).fill(0)));
});
check("replaying three fixed wins reproduces the CPU's replies",()=>{
  const scores=[[1,1,0,0,0,0,1,0,1,0,0],[0,0,1,0,0,0,1,1,1,0,0,0],[0,0,1,0,0,0,0,1,1,0,1,0]];
  for(const [i,k] of scores.entries()){
    const street=G.maps[i];let s=G.initial(street);
    for(const v of k){if(s.turn%2)assert.equal(v,G.computer(street,s));s=G.play(street,s,v).state;}
    assert.equal(s.end.winner,0);assert.deepEqual(s,G.replay(street,k).state);
  }
});
