const assert=require("node:assert/strict");
const r=require("../rules.js");
const boat=(x,y,heading="E",leg=0)=>({x,y,heading,leg});
const move=(p)=>({boat:p,note:"Clear sailing"});
const gates=[{x:4.5,y:2},{x:8.5,y:5},{x:11.5,y:3}];
assert.match(r.aim(boat(4,0),"E","N",gates).note,/Outside gate/);
assert.equal(r.aim(boat(4,1),"E","S",gates).boat.leg,1);
assert.equal(r.aim(boat(4,0),"S","E",gates).boat.leg,0); // hits the endpoint
assert.equal(r.aim(boat(11,3,"E",2),"E","S",gates).boat.leg,3);
assert.equal(r.aim(boat(11,0,"E",2),"E","S",gates).boat.leg,2);
assert.equal(r.aim(boat(1,2),"E","E",gates).boat.x,1);
assert.equal(r.aim(boat(1,2,"S"),"N","E",gates).boat.x,1);
assert.equal(r.contact(boat(0,1),boat(0,2),boat(1,2),boat(1,1)),true);
const swapped=r.adjudicate([boat(1,0),boat(1,1)],[move(boat(1,1)),move(boat(1,0))],["S","N"]);
assert.match(swapped[0].note,/both yield/);
const contested=r.adjudicate([boat(0,2),boat(0,1)],[move(boat(1,2)),move(boat(1,2))],["E","S"]);
assert.match(contested[1].note,/Yielded/);
let checked=0, finishes=0;
for(let seed=0;seed<64;seed++){
  let s=r.start(seed); const rounds=[];
  while(!s.result){
    const own=r.pilot(s,0), rival=r.pilot(s,1); rounds.push(own);
    for(let i=0;i<2&&!s.result;i++){
      const orders=[own[i],rival[i]], norm=r.step(s,orders);
      const mirror=r.step({...s,boats:s.boats.slice().reverse()},orders.slice().reverse());
      assert.deepEqual(norm.state.boats,mirror.state.boats.reverse());
      assert.deepEqual(norm.notes,mirror.notes.reverse());
      const [a,b]=norm.state.boats;
      assert.notDeepEqual([a.x,a.y],[b.x,b.y]);
      s=norm.state; checked++;
    }
  }
  assert.deepEqual(r.replay(seed,rounds).state,s);
  if(!s.result.timed)finishes++;
}
assert.ok(finishes>48);
console.log(JSON.stringify({seeds:64,beats:checked,finishLineResults:finishes,timeoutResults:64-finishes,checks:"correct gate side and endpoint, finish gate, no-go, tack cost, crossing, swap, priority, swapped-order invariance, replay"},null,2));

// A priority holder cannot sail through a boat forced to remain at its starting point.
const blocked=r.adjudicate([boat(0,6,"S"),boat(1,6,"N")],[move(boat(2,6)),move(boat(2,6))],["S","E"]);
assert.deepEqual(blocked.map(x=>[x.boat.x,x.boat.y]),[[0,6],[1,6]]);
// North–south reflection of the course and commands preserves single-boat moves.
const flip={N:"S",S:"N",E:"E",H:"H"}, mirrored=gates.map(g=>({...g,y:6-g.y}));
let reflections=0;
for(let x=0;x<12;x++)for(let y=0;y<7;y++)for(const air of ["N","E","S"])for(const heading of ["N","E","S"])for(const f of r.flags){
  const b=boat(x,y,heading,x<5?0:x<9?1:2);
  const a=r.aim(b,f,air,gates);
  const other=r.aim({...b,y:6-y,heading:flip[heading]},flip[f],flip[air],mirrored);
  assert.deepEqual(other.boat,{...a.boat,y:6-a.boat.y,heading:flip[a.boat.heading]});
  reflections++;
}
console.log("Mirrored single-boat transitions:",reflections,". Yielded-boat swept path: clear.");
