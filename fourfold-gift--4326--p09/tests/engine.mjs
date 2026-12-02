import assert from 'node:assert/strict';
import fs from 'node:fs';
import {IDS, LINES, matching, wins, play, fresh, legal, replay, readRecord, record, coord, choose, analysis, threats, winningCells} from '../engine.mjs';

let quartets = 0;
for (let a=0; a<13; a++) for(let b=a+1; b<14; b++) for(let c=b+1; c<15; c++) for(let d=c+1; d<16; d++) {
  const q=[a,b,c,d];
  const expected=[0,1,2,3].reduce((n,bit) => n + (q.every(v => ((v>>bit)&1) === ((a>>bit)&1)) ? 1<<bit : 0),0);
  assert.equal(matching(q),expected); quartets++;
}
for(const line of LINES) {
  const board=Array(16).fill(-1);
  line.forEach((c,i) => board[c] = i*2);
  assert.equal(wins(board,line[3])[0].cells.join(','),line.join(','));
}
const actions=[0,0,2,1,4,2];
const s=replay(actions);
assert.deepEqual(winningCells(threats(s.board),6),[3]);
assert.deepEqual(winningCells(threats(s.board),9),[]);
assert.equal(play(play(s,6),3).winner,0);
assert.throws(()=>play(s,2));
assert.throws(()=>readRecord({}));
assert.throws(()=>readRecord(record('duo',[0,0,0])));
assert.throws(()=>readRecord(record('duo',[0,0,2,0])));
assert.throws(()=>readRecord(record('duo',[...actions,6,3,9])));
assert.throws(()=>readRecord({format:'fourfold-gift/1',mode:'duo',moves:[{give:'3'}]}));
assert.deepEqual(readRecord(record('duo',actions)).actions, actions);
assert.equal(choose(play(s,6)),3);
assert(!winningCells(threats(s.board), choose(s)).length);
console.log('PASS',quartets,'distinct quartets, all 10 lines, forced win/avoid loss, illegal histories, JSON roundtrip.');

for(const file of fs.readdirSync(new URL('../fixtures/',import.meta.url)).filter(f=>f.endsWith('.json'))) {
  const sample=JSON.parse(fs.readFileSync(new URL('../fixtures/'+file,import.meta.url)));
  const {state}=readRecord(sample);
  console.log(file,state.phase,state.winner ?? '—', state.lines.map(l=>l.cells.map(coord).join(' ')+' / '+l.attributes.join('、')).join('; '));
}
