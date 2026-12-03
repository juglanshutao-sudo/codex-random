import assert from 'node:assert/strict';
import {acts,stops} from '../playbill.mjs';
import {pose,collision,shadows,compare,ink,turn} from '../geometry.mjs';
const ring=[[0,0],[10,0],[10,10],[0,10]],hole=[[2,2],[8,2],[8,8],[2,8]];
const h=ink([[ring,hole]]),r=ink([[ring]]);
assert.equal(compare(h,r).intersection,64);
assert.equal(compare(r,r).union,100);
assert.equal(compare(ink([[ring,hole],[hole]]),r).equal,true);
assert.equal(compare([],[]).equal,true);
assert.throws(()=>pose(acts[0].panels,[12,0]));
assert.throws(()=>turn(acts[0].panels,[45,-45],2,0));
let totalFalse=0,crossingOnly;
for(const [i,a] of acts.entries()){
 const goal=shadows(a.panels,a.target),start=a.start;
 assert.equal(collision(pose(a.panels,a.target)),null);
 assert.equal(collision(pose(a.panels,start)),null);
 const queue=[{angles:start,path:[]}],seen=new Set([String(start)]);
 let solvedPath,frontOnly,sideOnly,solutions=0,rejected=0;
 for(let n=0;n<queue.length;n++){
   const {angles,path}=queue[n];
   const sides=shadows(a.panels,angles).map((p,j)=>compare(p.ink,goal[j].ink).equal);
   if(sides.every(Boolean)){solutions++;solvedPath??=path;}
   if(sides[0]&&!sides[1])frontOnly??=angles;
   if(sides[1]&&!sides[0])sideOnly??=angles;
   for(let j=0;j<angles.length;j++)for(const d of stops){
     const {next,hit}=turn(a.panels,angles,j,d);
     if(hit){
       rejected++;
       const hypothetical=[...angles];hypothetical[j]=d;
       if(!crossingOnly&&!collision(pose(a.panels,hypothetical)))crossingOnly={act:i+1,angles,joint:j+1,attempt:d,hit};
       continue;
     }
     if(!seen.has(String(next))){seen.add(String(next));queue.push({angles:next,path:[...path,[j+1,d]]});}
   }
 }
 assert.ok(solvedPath?.length);totalFalse+=!!frontOnly+!!sideOnly;
 console.log(JSON.stringify({act:i+1,title:a.title,reachable:seen.size,solutions,shortestFromStart:solvedPath,frontOnly,sideOnly,rejectedDirectedMoves:rejected}));
}
assert.ok(totalFalse>0);
assert.ok(crossingOnly,"expected a turn obstructed only between detents");
console.log(JSON.stringify({crossingOnly}));
