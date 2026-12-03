const assert=require("node:assert/strict");
const fs=require("node:fs"),P=require("../src/press.js"),F=require("../src/folio.js");
const sample=require("../examples/tidebook.json");
const folds=[[],["L"],["R"],["L","R"],["R","L"]];
let seed=10648;
function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
let obligations=0;
for(let rows=1;rows<=5;rows++)for(let cols=2;cols<=4;cols++)for(const rate of [0,.25,.5,.75,1]){
  const p={format:"turnleaf/1",title:"测试",author:"test",rows,cols,windows:{L:[],R:[]},states:[]};
  const base=Array.from({length:rows},(_,r)=>Array.from({length:cols},(_,c)=>"C"+r+c));
  for(const wing of ["L","R"])for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){
    if(random()<rate)p.windows[wing].push([r+1,c+1]);
  }
  for(const [i,order] of folds.entries()){
    const canvas=structuredClone(base);
    for(const wing of order)for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){
      if(!p.windows[wing].some(h=>h[0]===r+1 && h[1]===c+1))canvas[r][cols-1-c]=wing+r+c;
    }
    p.states.push({name:"读态"+i,folds:order,lines:canvas});
  }
  const solution=F.solve(p);assert.equal(solution.conflicts.length,0);
  for(const [i,s] of p.states.entries())for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){
    assert.equal(solution.ink[solution.projections[i][r][c].id],s.lines[r][c]);obligations++;
  }
}
const invalid=[
 p=>p.rows=0,p=>p.cols=5,p=>p.windows.L.push([1,1]),
 p=>p.windows.R.push([0,2]),p=>p.states[0].folds=["R","R"],p=>p.states[0].folds=["U"],
 p=>p.states[0].name=p.states[1].name,p=>p.states[0].lines[0][0]="五个字以上",
 p=>p.states[0].lines[0]=[],p=>p.title="\u0000",p=>p.states=[],p=>p.states[0].lines[0][1]=" "
];
for(const wrong of invalid){const p=structuredClone(sample);wrong(p);assert.throws(()=>F.validate(p));}
const fault=require("../examples/conflict.json");for(const output of [()=>P.sheet(fault,"front"),()=>P.htmlDocument(fault,"book")])assert.throws(output,/冲突/);
const q=structuredClone(sample);q.title='</script>';assert(!P.htmlDocument(q,"print").includes("</script>"));
console.log(JSON.stringify({seed:10648,dimensions:15,window_rates:[0,.25,.5,.75,1],physical_layouts:75,forward_obligations:obligations,invalid_inputs:invalid.length,blocked_conflicting_outputs:2},null,2));
