import {writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {advance, rewind, travel} from '../src/engine.mjs';
if (process.argv[2] === '--recover') {
  const {end, rule, steps}=JSON.parse(process.argv[3]);
  writeFileSync(1,JSON.stringify(travel(end, rule, -steps)));
  process.exit();
}
const byWidth=[];
let checks=0, oracleChecks=0;
for (let w=1;w<=4;w++) {
  const bits = n=>n.toString(2).padStart(w,'0');
  for (let a=0;a<2**w;a++) for (let b=0;b<2**w;b++) {
    const pair=[bits(a),bits(b)];
    for (let rule=0;rule<256;rule++){
      assert.deepEqual(rewind(advance(pair,rule),rule),pair);
      assert.deepEqual(advance(rewind(pair,rule),rule),pair);
      checks+=2;
    }
    for (const rule of [0,255,90,240,170]) {
      const expected=[...pair[0]].map((cell,x)=>{
        const left=Number(pair[1][(x+w-1)%w]), right=Number(pair[1][(x+1)%w]);
        const value=({0:0,255:1,90:left^right,240:left,170:right})[rule];
        return Number(cell)^value;
      }).join('');
      assert.equal(advance(pair,rule)[1],expected);
      oracleChecks++;
    }
  }
  byWidth.push({width:w,rule_state_pairs:256*4**w});
}
let rng=0x6d5a18c2;
const next=()=>{rng=(Math.imul(rng,1664525)+1013904223)>>>0; return rng};
const cold=[];
for (const w of [7,16,51,95,127]) {
  const row=()=>Array.from({length:w},()=>next()>>>31).join('');
  const start=[row(),row()], rule=next()%256, steps=101+(next()%199);
  const end=travel(start,rule,steps);
  const raw=spawnSync(process.execPath,[process.argv[1],'--recover',JSON.stringify({end,rule,steps})],{encoding:'utf8'});
  assert.equal(raw.status,0);
  assert.deepEqual(JSON.parse(raw.stdout),start);
  cold.push({width:w,rule,steps,start,end,recovered:JSON.parse(raw.stdout)});
}
console.log(JSON.stringify({byWidth,inverseAssertions:checks,independentKnownRuleAssertions:oracleChecks,seed:'0x6d5a18c2',coldProcessTrials:cold},null,2));
