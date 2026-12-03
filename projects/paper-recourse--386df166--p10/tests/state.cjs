'use strict';
const assert=require('node:assert/strict');
const {scenes,newCase,options,advance,canRewind,rewind,bookmark,validSave}=require('../story.js');
const queue=[[newCase(),[]]],seen=new Set(),ends={},counts={};
for(let i=0;i<queue.length;i++){
 const [s,route]=queue[i],key=JSON.stringify(s);if(seen.has(key))continue;
 seen.add(key);assert.ok(validSave(s));
 const page=s.trail.at(-1);
 if(scenes[page].end){ends[page]??=route;counts[page]=(counts[page]||0)+1;}
 for(const [dest] of options(s))queue.push([advance(s,dest),[...route,dest]]);
 if(canRewind(s)){
   const t=rewind(s);assert.equal(t.left,s.left-1);assert.deepEqual(t.learned,s.learned);
   assert.equal(t.trail.length,s.mark+1);queue.push([t,[...route,'撤回']]);
 }
 if(!scenes[page].end&&s.mark!==s.trail.length-1)queue.push([bookmark(s),[...route,'移签']]);
}
for(const [id,c] of Object.entries(scenes))if(c.end)assert.ok(ends[id]);
for(const invalid of [null,{}, {...newCase(),trail:['desk','correct']},{...newCase(),left:3},{...newCase(),learned:['bowls']},{...newCase(),trail:['desk','silence'],mark:1}])assert.equal(validSave(invalid),false);
assert.equal(ends.correct.filter(x=>x==='撤回').length,2);
console.log(JSON.stringify({states:seen.size,counts,shortest:ends},null,2));
