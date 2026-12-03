"use strict";
const assert=require("node:assert/strict"),test=require("node:test");
const E=require("../engine"),B=require("../records");
test("known answers on 3 by 2 and 2 by 2; terminal includes pivots",()=>{
 let s=E.play(E.play(E.fresh(3,2),["p",0,1]),["p",2,5]);
 assert.deepEqual(E.moves(s),[["p",3,4],["r",0,3],["r",1,4]]);
 assert.deepEqual(E.moves(E.play(s,["p",3,4])),[]);
 const square=E.fresh(2,2);
 assert.ok(E.solve(square).scores.every(x=>x.v===1));
 const rescue=B.base("last");
 assert.ok(E.moves(rescue).length>0&&E.moves(rescue).every(m=>m[0]==="r"));
});
test("pivot spends only mover's pin, leaves other endpoint free and preserves ownership",()=>{
 const s=B.base("needle"),k=E.key(s),after=E.play(s,["r",11,16]);
 assert.equal(E.key(s),k);assert.deepEqual(after.pins,[false,true]);
 assert.equal(E.cells(after)[12],-1);assert.ok(after.tiles.some(t=>t.join()==="0,11,16"));
 assert.throws(()=>E.play(s,["r",11,10])); // occupied/collinear
 assert.throws(()=>E.play(s,["r",11,12])); // current tip
 assert.throws(()=>E.play(s,["r",11,6+1])); // diagonal
 assert.throws(()=>E.play(s,["r",2,3])); // opponent
 assert.throws(()=>E.play(s,["p",0,1])); // collision
 assert.throws(()=>E.play(E.fresh(),["p",4,5])); // edge wrap
 const humanAgain=E.play(after,E.moves(after)[0]);
 assert.ok(E.moves(humanAgain).every(m=>m[0]!=="r"));
 assert.throws(()=>E.play(s,["r",0,-5]));
});
/* Independent implementation. Board cells point to their partner; reconstruct
   lateral pivots by perpendicular dot product, with no engine move enumeration. */
function oracle(s){
 const n=s.w*s.h,peer=Array(n).fill(-1),owner=Array(n).fill(-1);
 for(const [p,a,b] of s.tiles){peer[a]=b;peer[b]=a;owner[a]=owner[b]=p;}
 const children=[];
 for(let a=0;a<n;a++)for(let b=0;b<n;b++){
  const dx=b%s.w-a%s.w,dy=Math.floor(b/s.w)-Math.floor(a/s.w);
  if(Math.abs(dx)+Math.abs(dy)!==1||peer[b]>=0)continue;
  if(peer[a]===-1){
   if(!(s.turn===0?dx===1:dy===1))continue;
   children.push({m:["p",a,b],s:{...s,turn:1-s.turn,tiles:[...s.tiles,[s.turn,a,b]]}});
  }else{
   if(!s.pins[s.turn]||owner[a]!==s.turn)continue;
   const old=peer[a];
   if(dx*(old%s.w-a%s.w)+dy*(Math.floor(old/s.w)-Math.floor(a/s.w))!==0)continue;
   const pins=s.pins.slice();pins[s.turn]=false;
   children.push({m:["r",a,b],s:{...s,pins,turn:1-s.turn,tiles:s.tiles.filter(t=>t[1]!==a&&t[2]!==a).concat([[s.turn,Math.min(a,b),Math.max(a,b)]])}});
  }
 }
 return children;
}
test("independent exhaustive minimax reproduces all curated winning sets",()=>{
 const win=s=>oracle(s).some(x=>!win(x.s));
 for(const [id,want] of Object.entries({needle:[["r",11,16]],reserve:[["p",11,12]],last:[["r",14,9],["r",14,19]]})){
  const s=B.base(id),get=x=>x.map(v=>v.join()).sort();
  assert.deepEqual(get(oracle(s).filter(x=>!win(x.s)).map(x=>x.m)),get(want));
  assert.deepEqual(get(E.solve(s).scores.filter(x=>x.v===1).map(x=>x.m)),get(want));
 }
});
test("every reachable 3x3 position agrees with independent legality and successor states",()=>{
 const seen=new Set();
 function walk(s){
  const k=E.key(s);if(seen.has(k))return;seen.add(k);
  const valid=oracle(s);
  assert.deepEqual(E.moves(s).map(m=>m.join()).sort(),valid.map(x=>x.m.join()).sort());
  for(const x of valid){assert.equal(E.key(E.play(s,x.m)),E.key(x.s));walk(x.s);}
 }
 walk(E.fresh(3,3));assert.equal(seen.size,199);console.log("reachable 3x3 states:",seen.size);
});
test("bounded analysis never relabels a partial search as a proof",()=>{
 assert.equal(E.solve(B.base("needle"),1).exact,false);assert.equal(E.advise(B.base("open")).exact,false);
 assert.equal(E.advise(B.base("needle")).exact,true);
});
test("portable record reconstructs all five moves and rejects corrupted/extra/oversize records",()=>{
 const line=[["r",11,16],["p",3,8],["p",12,13],["r",7,6],["p",20,21]];
 const raw=B.encode("needle",line),d=B.decode(raw);
 assert.equal(E.moves(B.stateAt(d.stage,d.moves,5)).length,0);
 assert.throws(()=>B.decode(raw.replace("11,16","11,11")),/第 1 手/);
 assert.throws(()=>B.decode(B.encode("needle",line.concat([["p",0,1]]))),/第 6 手/);
 for(const bad of ["x","{}",B.encode("__proto__",[]),B.encode("needle",[null])," ".repeat(10001)])assert.throws(()=>B.decode(bad));
});

test("the stage field must be a supported string, including for zero moves",()=>{
  for(const stage of [["needle"],{name:"needle"},null,7]) {
    assert.throws(()=>B.decode(B.encode(stage,[])),/棋局/);
  }
  assert.equal(B.decode(B.encode("needle",[])).stage,"needle");
});
test("twelve curated and four replay resource variants agree with the independent solver",()=>{
  const win=s=>oracle(s).some(x=>!win(x.s));
  const positions=["needle","reserve","last"].map(id=>[id,B.base(id)]);
  positions.push(["needle after B3-B4",E.play(B.base("needle"),["r",11,16])]);
  for(const [id,s] of positions){
    const before=E.key(s), rows=E.comparePins(s);
    assert.equal(rows.length,4);
    assert.equal(rows.filter(row=>row.actual).length,1);
    for(const row of rows){
      const variant={...s,pins:row.pins};
      const children=oracle(variant);
      assert.ok(row.exact);
      assert.equal(row.legalCount,children.length);
      const expected=children.filter(x=>!win(x.s)).map(x=>x.m.join()).sort();
      assert.deepEqual(row.winners.map(m=>m.join()).sort(),expected);
      if(process.argv.includes("--variants")){
        console.log([id,s.turn===0?"H":"V",row.pins.map(x=>Number(x)).join(""),row.actual?"actual":"hypothetical",
          row.legalCount,row.winners.map(m=>E.label(s,m)).join(" / ")||"—"].join("\t"));
      }
    }
    assert.equal(E.key(s),before);
  }
  const needle=E.comparePins(B.base("needle"));
  assert.deepEqual(needle[0].winners,[["r",11,16]]);
  assert.deepEqual(needle[3].winners,[["p",20,21]]);
  const depleted=E.comparePins(B.base("last"))[3];
  assert.equal(depleted.legalCount,0);
  assert.equal(E.comparePins(B.base("open")),null);
  assert.ok(E.comparePins(B.base("needle"),1).every(row=>!row.exact));
});
