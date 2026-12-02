import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {levels} from '../levels.mjs';
import {replay} from '../physics.mjs';
const runs=JSON.parse(readFileSync(new URL('witnesses.json',import.meta.url)));
for(const [i,level] of levels.entries()){
 const play=replay(level,runs[i]);
 console.log(level.name,play.result,play.pos,play.turns.map(t=>t.events.map(e=>e.kind)));
 assert.equal(play.result,'won');assert.equal(play.next,level.targets.length);
 assert.equal(runs[i].length,level.par);
 assert.deepEqual(play,replay(level,JSON.parse(JSON.stringify(runs[i]))));
}
