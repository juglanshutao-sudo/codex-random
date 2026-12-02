import {start,settle,record} from '../engine.mjs';
import {readFileSync} from 'node:fs';
const source=process.argv[2];
if(source) {
  const {replay}=await import('../engine.mjs');
  const s=replay(JSON.parse(readFileSync(source,'utf8')));
  console.log(JSON.stringify({turn:s.turn,ending:s.ending,cash:s.cash,salt:s.salt,quay:s.quay,ward:s.ward,hunger:s.hunger}));
} else {
  let s=start(1703);
  for(const [tax,buy,ration,pledge] of [
    [1,2,1,'quay'],[0,2,1,'ward'],[1,2,2,'free'],
    [1,0,1,'free'],[1,1,1,'quay'],[0,1,1,'free']
  ]) s=settle(s,{tax,buy,ration,pledge});
  console.log(JSON.stringify(record(s),null,2));
}
