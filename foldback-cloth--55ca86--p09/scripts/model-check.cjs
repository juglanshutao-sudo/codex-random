"use strict";
const assert=require("node:assert/strict");
const w=require("../weave.js");
const cases={};
const same=(n)=>Array(12).fill(String(n).repeat(12));
const blank=same(0), dark=same(1);
const center=blank.slice();w.setCell(center,5,4,1);
const stair=blank.map((_,y)=>"1".repeat(y)+"0".repeat(12-y));
const F=blank.slice();
for(let y=2;y<10;y++) for(let x=2;x<8;x++)if(x===2 || y===2 || y===5&&x<6)w.setCell(F,y,x,1);
const windowShape=blank.slice();
for(let y=1;y<6;y++) for(let x=4;x<10;x++)if(y===1||y===5||x===4||x===9)w.setCell(windowShape,y,x,1);
for(const [name,front] of Object.entries({blank,dark,center,stair,F,window:windowShape,boat:w.example().front})) {
  const doc=w.read({...w.example(),front}),draft=w.draft(doc),back=w.backOf(front);
  for(let y=0;y<12;y++)for(let x=0;x<12;x++)assert.notEqual(back[y][11-x],front[y][x]);
  assert.deepEqual(w.backOf(back),front);
  for(const p of draft.picks) for(let e=0;e<48;e++){
    const sameLayer=(e%2)===p.shuttle,raised=p.ends.includes(e+1);
    assert.equal(raised,p.shafts.includes(draft.threading[e]));
    if(sameLayer)assert.equal(raised,(Math.floor((p.pick-1)/2)%2)===(Math.floor(e/2)%2));
    else assert.equal(raised?e%2:p.shuttle,+front[12-p.row][Math.floor(e/4)]);
  }
  cases[name]={shafts:draft.shafts,front,back};
}
const bad=[null,{}, {...w.example(),title:""}, {...w.example(),title:"\n"},
  {...w.example(),front:Array(12).fill("1".repeat(11))},
  {...w.example(),colors:["#ffffff","#FFFFFF"]},
  {...w.example(),wishes:Array(12).fill(" ".repeat(12))}];
for(const x of bad)assert.throws(()=>w.read(x));
const colors=w.example();colors.wishes[0]="1..........0";
assert.deepEqual(w.conflicts(colors),[{x:12,row:12,expected:"0",actual:"1"}]);
console.log(JSON.stringify({cases,invalid_documents_rejected:bad.length,assertions_per_valid_case:"144 mirrored pairs + involution + 2304 direct lift and grouped shaft reconstructions",conflict_fixture:w.conflicts(colors)},null,2));
