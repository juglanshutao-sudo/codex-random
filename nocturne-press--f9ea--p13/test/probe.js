const assert=require('node:assert/strict');
const {DEFAULT,R,geometry}=require('../engine.js');
for(const field of ['drift','halo','split']){
 const g=geometry({...DEFAULT,field,density:100,figures:7});
 let min=Infinity;
 for(let i=0;i<g.stars.length;i++)for(let j=0;j<i;j++){
  const a=g.stars[i],b=g.stars[j]; min=Math.min(min,Math.hypot(a.x-b.x,a.y-b.y));
 }
 assert.ok(min>=g.space && g.groups.every(group=>group.ids.length>=4));
 const central=g.stars.filter(p=>Math.abs((p.x-R.x)/R.w-.5)<.18&&Math.abs((p.y-R.y)/R.h-.5)<.18).length;
 console.log(field, g.stars.length,'stars, nearest pair',min.toFixed(3),'central box',central,'groups',g.groups.length);
}
