const assert = require('node:assert/strict'),path=require('node:path');
const models=require('../oracle.json'),o=require(path.join(process.cwd(),'optics'));
const D=[[0,-1],[1,0],[0,1],[-1,0]];
let total=0;
for(const m of models){
  const g=o.geometry(m.rows);
  for(const [idx,layout] of m.layouts.entries()){
    const grid=m.rows.join('').split(''); let n=0;
    for(const [i,c] of grid.entries())if(c==='?')grid[i]=layout[n++];
    for(const [p,wanted] of m.sigs[idx].entries()){
      const {exit,steps}=o.hypothesis(g,layout,p);
      assert.equal(exit,wanted);assert(steps.length>0);
      let [x,y,d]=g.ports[p];
      for(const step of steps){
        assert.deepEqual([step.x,step.y,step.incoming],[x,y,d]);
        assert(x>=0&&x<g.w&&y>=0&&y<g.h);
        let [vx,vy]=D[d];
        if(grid[y*g.w+x]==='/') [vx,vy]=[-vy,-vx];
        else if(grid[y*g.w+x]===String.fromCharCode(92)) [vx,vy]=[vy,vx];
        x+=vx;y+=vy;d=D.findIndex(([a,b])=>a===vx&&b===vy);
        assert.equal(step.outgoing,d);
      }
      assert(x<0||x>=g.w||y<0||y>=g.h);
      const rev=o.hypothesis(g,layout,exit);
      assert.deepEqual(rev.steps.map(s=>[s.x,s.y]),steps.map(s=>[s.x,s.y]).reverse());
      total++;
    }
  }
}
console.log(total,'proposed-layout traces across every layout and port matched the independently generated endpoint oracle, direction reflection, cell adjacency, and reciprocal path.');
