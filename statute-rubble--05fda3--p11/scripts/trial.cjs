const assert=require("node:assert/strict");
const e=require("../engine"),b=e.compile(require("../levels")[2]);
for(const [prefix,choice,coords,remaining] of [
  ["UU",0,"B3,C3,D3",null],["URR",1,"F3,F4,F5",18]
]){
  const s=[...prefix].reduce((s,a)=>e.turn(b,s,a).state,e.initial(b));
  const before=JSON.stringify(s);
  const r=e.turn(b,s,"S"+choice);
  assert.equal(r.reason,"");
  const footprint=e.cells(b,r.state,choice).map(p=>e.coord(b,p));
  assert.equal(footprint.join(","),coords);
  const solution=e.solve(b,r.state);
  assert.equal(solution.path?.length??null,remaining);
  assert.equal(JSON.stringify(s),before);
  console.log(JSON.stringify({prefix,law:b.laws[choice].words,footprint,remaining,visited:solution.visited}));
}
