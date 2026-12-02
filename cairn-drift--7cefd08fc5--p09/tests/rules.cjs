const assert=require("node:assert/strict");
const C=require("../engine");
const fs=require("node:fs");
const types=board=>Object.fromEntries(Object.entries(board).map(([k,s])=>[k,s.map(id=>id[0]).join("")]));
const fork=C.create("fork"),cut=C.step(fork,["C3","D3"]);
assert.deepEqual(types(cut.lost),{A5:"W",B2:"BW",B4:"BWB",C2:"B"});
assert.deepEqual(types(cut.state.board),{E2:"AW",E3:"A",D3:"BW",D4:"W"});
assert.deepEqual(cut.state.board.D3,["BD30","WC30"]);
assert.deepEqual(cut.paths.D3,["D3","E2"]);
assert.deepEqual(C.scores(cut.state.board),{W:5,B:0});
assert.deepEqual(C.actions(cut.state),[null]);
const forced=C.step(cut.state,null).state;
assert.deepEqual(C.actions(forced).sort(),[["D4","D3"],["D4","E3"]].sort());
const joined=C.step(forced,["D4","E3"]).state;
assert.equal(joined.passes,0);
const final=C.step(C.step(joined,null).state,null).state;
assert.equal(final.passes,2);
assert.deepEqual(C.scores(final.board),{W:6,B:0});
assert.deepEqual(C.actions(final),[]);
assert.throws(()=>C.step(final,null));
assert.throws(()=>C.step(fork,null));
assert.deepEqual(C.readReplay(JSON.parse(fs.readFileSync(require.resolve("../examples/broken-ridge.json"),"utf8"))).state,joined);
for (const bad of [null,{}, {format:"cairn-drift/1",study:"constructor",moves:[]},
  {format:"cairn-drift/1",study:"fork",moves:[["C3","C1"]]},
  {format:"cairn-drift/1",study:"fork",moves:[null]}]) assert.throws(()=>C.readReplay(bad));
const vault=C.create("vault"), carried=C.step(vault,["B3","D3"]);
assert.equal(vault.board.C3,undefined);
assert.deepEqual(types(carried.state.board).D3,"BAW");
assert.deepEqual(carried.paths.D3,["D3"]);
assert.deepEqual(carried.state.board.D3,["BD30","AB30","WB31"]);
const ring={...fork,board:Object.fromEntries(["C3",...C.rays("C3")].map(k=>[k,["W"+k]]))};
assert.deepEqual(C.goals(ring,"C3"),[]);
assert.deepEqual(C.goals({...fork,turn:"W"},"E3"),[]);
const colours=stack=>stack.map(t=>t[0]).join("");
const studies={};
for(const id of Object.keys(C.studies)){
  const start=C.create(id),cache=new Map();
  const value=C.solve(start,cache);
  // Check reachable positions against a separate connected-component formulation.
  let transitions=0,visited=new Set();
  function verify(s){
    const marker=JSON.stringify(s); if(visited.has(marker)) return;visited.add(marker);
    for(const move of C.actions(s)){
      const p=C.step(s,move);transitions++;
      if(move){
        const b={...s.board,[move[1]]:[...s.board[move[1]],...s.board[move[0]]]};
        delete b[move[0]];
        const remaining=new Set(Object.keys(b)),kept={},lost={};
        while(remaining.size){
          const component=[remaining.values().next().value];remaining.delete(component[0]);
          for(let i=0;i<component.length;i++)for(const k of C.rays(component[i]))if(remaining.delete(k))component.push(k);
          const bucket=component.some(k=>colours(b[k]).includes("A"))?kept:lost;
          for(const k of component)bucket[k]=b[k];
        }
        assert.deepEqual(kept,p.state.board);assert.deepEqual(lost,p.lost);
        for(const [k,path] of Object.entries(p.paths)){
          assert.equal(path[0],k);assert.ok(colours(kept[path.at(-1)]).includes("A"));
          assert.equal(new Set(path).size,path.length);
          for(let i=1;i<path.length;i++)assert.ok(C.rays(path[i-1]).includes(path[i]));
        }
      }
      verify(p.state);
    }
  }
  verify(start);studies[id]={value,cache:cache.size,states:visited.size,transitions};
}
assert.deepEqual(Object.values(studies).map(s=>s.value),[6,6,-8]);
console.log(JSON.stringify({hand_checked:"two islands, buried moving anchor, jumped gap, surrounded, passes, terminal, replay",studies},null,2));
