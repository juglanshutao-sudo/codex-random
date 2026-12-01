const assert=require('node:assert/strict');
const {position,play}=require('../engine.js');
const {choose, load, frames}=require('../match.js');
const copper=Array.from({length:7},(_,r)=>r*7+3);
const mint=[0,1,7,8,14,15];
const moves=[];
copper.forEach((cell,r)=>{moves.push(cell);if(r<mint.length)moves.push(mint[r]);});
const record={version:1,mode:'local',moves};
const states=frames(load(record));
assert.equal(states.at(-1).winner,1);
assert.deepEqual(states.at(-1).chain,copper);
assert.throws(()=>load({...record,moves:[...moves,48]}));
assert.throws(()=>load({...record,moves:[0,0]}));
assert.throws(()=>load({...record,moves:['swap']}));
assert.throws(()=>load({...record,moves:[0,1,'swap']}));
assert.throws(()=>load({...record,moves:['2']}));
assert.throws(()=>load({...record,mode:'stranger'}));
assert.throws(()=>load({...record,version:2}));
const threat=states.at(-2);
assert.equal(play(threat,choose(threat)).winner,1); // either winning edge cell
const direct=position();
for(let row=0;row<6;row++) direct.board[row*7+3]=1;
direct.turn=2;direct.ply=12;direct.board[44]=2;
assert.equal(choose(direct),45); // only remaining edge cell that copper can use
assert.equal(choose(play(position(),24)),'swap');
const sample=frames({version:1,mode:'local',moves:[24,'swap',0]});
assert.deepEqual(sample.map(s=>s.owners),[[0,1],[0,1],[1,0],[1,0]]);
console.log('Replay, invalid records, immediate tactics and swap passed.');
