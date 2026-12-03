"use strict";
const assert = require("node:assert/strict");
const M = require("../engine.js");
const G = require("../game.js");
const graph=G.levels[2].graph;
const start=[0,1,0,-1,4];
assert.equal(M.route(graph,start).length,2);
assert.deepEqual(M.shortestRoute(graph,start),[[4,-1]]);
assert.deepEqual(M.shortestRoute(graph,[1,1,0,0,2]),[]);
assert.equal(M.shortestRoute(M.adjacency(3,[[0,1],[1,2],[2,0]]),[-1,1,0]),null);

// This oracle traverses the move graph in complete breadth-first layers. Its
// successor implementation works from edges and shares no solver or move code.
function transition(edges,b,v,sign){
  const out=b.slice();
  for(const [a,c] of edges){
    if(a===v){out[a]+=sign;out[c]-=sign;}
    if(c===v){out[c]+=sign;out[a]-=sign;}
  }
  return out;
}
function distance(edges,start){
  let layer=[start], depth=0;
  const seen=new Set([start.join(",")]);
  while(layer.length){
    if(layer.some(b=>b.every(v=>v>=0))) return depth;
    const next=[];
    for(const b of layer){
      for(let i=0;i<b.length;i++) for(const sign of [-1,1]){
        const child=transition(edges,b,i,sign), key=child.join(",");
        if(!seen.has(key)){seen.add(key);next.push(child);}
      }
    }
    layer=next;depth++;
    if(depth>12) throw Error("The finite regression scope exceeds the BFS budget");
  }
}
const fs=require("node:fs");
const path=require("node:path");
const root=path.resolve(__dirname,"..");
const oracle=fs.readFileSync(path.join(root,"evidence/oracle.jsonl"),"utf8").trim().split("\n").map(JSON.parse);
const lengths=new Map(),raw=[];
let improved=0,solvable=0,legacy=0,newSteps=0;
for(const row of oracle){
  const d=G.levels[row.level-1], optimal=M.shortestRoute(d.graph,row.start);
  assert.equal(optimal!==null,row.solvable);
  let breadth=null,reference=null;
  if(row.solvable){
    const key=[row.level,...row.start].join(",");
    if(!lengths.has(key)) lengths.set(key,distance(d.edges,row.start));
    breadth=lengths.get(key);
    assert.equal(optimal.length,breadth);
    const end=optimal.reduce((b,[v,s])=>transition(d.edges,b,v,s),row.start);
    assert.ok(end.every(v=>v>=0));
    reference=M.route(d.graph,row.start).length;
    assert.ok(breadth<=reference);
    if(breadth<reference) improved++;
    legacy+=reference;newSteps+=breadth;solvable++;
  }
  raw.push({level:row.level,grant:row.grant,k:row.k,take:row.take,start:row.start,v2:reference,bfs:breadth,v3:optimal?.length??null,route:optimal});
}
// A real dispatch followed by a real player move with a three-versus-one gap.
const counter=JSON.parse(fs.readFileSync(path.join(root,"evidence/v3/baseline.txt"),"utf8").split("\n")[0]);
let s=G.initial();
for(const e of [["level",2],["grant",counter.grant],["dispatch"],...counter.player_actions.map(([v,d])=>["move",v,d])])s=G.apply(s,e);
assert.deepEqual(s.take,counter.withdraw);
assert.deepEqual(G.balance(s),counter.start);
assert.deepEqual(M.route(graph,counter.start),counter.v2_route);
assert.deepEqual(M.shortestRoute(graph,counter.start),[counter.one_move]);
assert.equal(distance(G.levels[2].edges,counter.start),1);
assert.deepEqual(transition(G.levels[2].edges,counter.start,...counter.one_move),counter.result);
for(const name of ["in-progress","completed-shift"]){
  const archived=JSON.parse(fs.readFileSync(path.join(root,"examples/"+name+".json")));
  const restored=G.replay(archived);
  if(name==="completed-shift"){assert.deepEqual(restored.cleared,[0,1,2,3]);assert.deepEqual(restored.take,[0,0,0,0,0,2]);}
  else assert.deepEqual(G.balance(restored),[-1,0,0,2]);
}
const summary={layouts:raw.length,solvable,impossible:raw.length-solvable,distinct_solvable_bfs_starts:lengths.size,improved,old_total_steps:legacy,minimum_total_steps:newSteps,peak_minimum:Math.max(...lengths.values()),bfs_mismatches:0,legacy_archives_replayed:2};
if(process.argv.includes("--write-evidence")){
  fs.writeFileSync(path.join(root,"evidence/v3/distances.jsonl"),raw.map(r=>JSON.stringify(r)).join("\n")+"\n");
  fs.writeFileSync(path.join(root,"evidence/v3/summary.json"),JSON.stringify(summary,null,2)+"\n");
}
console.log(JSON.stringify(summary));
