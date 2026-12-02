import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {readData,files,lamp,makePair,inspect,xyz,pack,unpack,defaults} from '../src/color.mjs';
const data=readData(files.map(f=>readFileSync('data/'+f,'utf8')));
const trials=[];
for(const reference of ['D65','A']) for(const target of [0,1,18,48,50,95,99,100]) for(const variant of [1,2,805]) {
  const pair=makePair(data,reference,target,variant), endpoint=reference==='D65'?0:100;
  const l=lamp(data,endpoint), opposite=lamp(data,100-endpoint);
  const match=inspect(pair,l,true), switched=inspect(pair,opposite,true);
  const error=Math.max(...pair.flatMap(r=>xyz(l,r).map((v,i)=>Math.abs(v-l.white[i]*target/100))));
  const pairError=Math.max(...match.samples[0].xyz.map((v,i)=>Math.abs(v-match.samples[1].xyz[i])));
  const range=[Math.min(...pair.flat()),Math.max(...pair.flat())];
  assert.ok(range[0]>=0&&range[1]<=1&&error<=1e-6&&pairError<=1e-6&&match.delta<1e-6);
  if(target===48||target===50) assert.ok(switched.delta>3);
  if(target===0||target===100) assert.equal(switched.delta,0);
  trials.push({reference,target,variant,range,error,pairError,match:match.delta,opposite:switched.delta});
}
const pair=makePair(data,'D65',48,1);
const sample=pack({...defaults,mix:100},pair);
assert.deepEqual(unpack(sample,data).pair,pair);
writeFileSync('evidence/default-experiment.json',JSON.stringify(sample)+'\n');
const output={grid_points:data.length,trials,white:Object.fromEntries([['D65',0],['A',100]].map(([k,v])=>[k,lamp(data,v).white]))};
writeFileSync('evidence/v0.json',JSON.stringify(output,null,2)+'\n');
console.log(trials.length,'trials; max first-lamp XYZ residual',Math.max(...trials.map(x=>x.pairError)),'default ΔE76',trials.find(x=>x.reference==='D65'&&x.target===48&&x.variant===1).opposite);
