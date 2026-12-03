const assert=require("node:assert/strict"), fs=require("node:fs"),path=require("node:path");
const e=require("../engine"),books=require("../levels").map(e.compile),output=[];
const file=path.resolve(__dirname,"../examples/certificates.json");
for(const b of books) {
 const start=e.initial(b),solution=e.solve(b),baseline=e.solve(b,start,false);
 assert.ok(solution.path);assert.equal(baseline.path,null);
 let state=start;const stamps=[],trace=[];
 for(const action of solution.path){
  const old=JSON.stringify(state),r=e.turn(b,state,action);
  assert.equal(r.reason,"");assert.equal(JSON.stringify(state),old);state=r.state;
  trace.push({action,actor:e.coord(b,state.actor)});
  if(action[0]==="S"){
    const i=Number(action[1]),cells=e.cells(b,state,i);assert.equal(cells.length,3);assert.equal(new Set(cells).size,3);
    for(const p of cells)assert.ok(e.rubble(b,state,p));
    const gate=b.tiles.indexOf("ab"[i]);assert.ok(!e.gateClosed(b,state,gate));
    stamps.push({turn:trace.length,law:b.laws[i].words,wall:cells.map(p=>e.coord(b,p))});
  }
 }
 assert.ok(e.won(b,state));assert.equal(e.eyeCount(b,state),b.eyes.length);
 assert.equal(e.turn(b,state,"U").state,state);
 console.log(b.name,JSON.stringify({length:trace.length,visited:solution.visited,baseline,stamps}));
 output.push({name:b.name,steps:trace.length,stamps,trace});
}
assert.notDeepEqual(output[0].stamps[0].wall,output[1].stamps[0].wall);
const json=JSON.stringify(output,null,2)+"\n";
if(process.argv.includes("--write"))fs.writeFileSync(file,json);
else assert.equal(fs.readFileSync(file,"utf8"),json);
