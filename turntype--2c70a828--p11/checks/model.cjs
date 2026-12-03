const assert=require('node:assert/strict');
const fs=require('node:fs'), path=require('node:path');
const M=require('../model.js');
let checks=0;
for(const n of [1,2,3,4,11,12]){
  const front='ABCDEFGHIJKL'.slice(0,n),back='ZYXWVUTSRQPO'.slice(0,n);
  const p=M.project(front,back), templateBefore=M.guide('A');
  for(const turned of [false,true]){
    const before=M.view(p,turned)[0][0][2];M.dot(p,turned,0,2,0,before!=='1');
    assert.notEqual(M.view(p,turned)[0][0][2],before);checks++;
    assert.equal(M.view(p,!turned)[n-1][8][4],M.view(p,turned)[0][0][2]);checks++;
  }
  assert.deepEqual(M.read(JSON.parse(JSON.stringify(p))),p);checks++;
  assert.deepEqual(M.guide('A'),templateBefore);checks++;
}
for(const pair of [['A','AB'],['',''],['A'.repeat(13),'B'.repeat(13)],['ß','AB'],['字','字']]){
  assert.throws(()=>M.project(...pair));checks++;
}
for(const letter of 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'){
  const rows=M.guide(letter);assert.equal(rows.length,9);
  assert.ok(rows.every(row=>/^[01]{7}$/.test(row)));checks++;
}
for(const id of ['mom-wow','no-on']){
  const p=M.read(JSON.parse(fs.readFileSync(path.join(__dirname,'../examples',id+'.turntype.json'))));
  assert.equal(M.exportSvg(p),fs.readFileSync(path.join(__dirname,'../examples',id+'.svg'),'utf8'));checks++;
}
console.log(JSON.stringify({checks,failures:0,scope:'length bounds, both orientations, immutable guides, all 26 templates, strict word validation, example export equivalence'},null,2));
