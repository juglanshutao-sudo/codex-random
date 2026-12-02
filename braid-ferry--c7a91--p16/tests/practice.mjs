import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {createPractice,practiceSpec,parsePracticeWord,makeCert,solve,verifyCert} from '../src/engine.mjs';
const spec={start:[1,3,-1],target:[3],budget:3,max:5,insert:false};
const l=createPractice(spec),cert=makeCert(l,solve(l).path);
assert.deepEqual(verifyCert([],cert).states.at(-1),[3]);
assert.equal(cert.format,'braid-ferry/practice-1');
for(const bad of [{...spec,insert:'false'},{...spec,max:9},{...spec,budget:8},{...spec,start:[1,4]}, {...spec,target:[1,3,-1]}]){
  assert.throws(()=>createPractice(bad));
}
assert.throws(()=>createPractice({...spec,budget:1}),/No route within these bounds/);
const witness={start:[1,2,-1],target:[-2,1,2],max:5,budget:3,insert:true};
assert.equal(createPractice(witness).par,3);
assert.throws(()=>createPractice({...witness,insert:false}),/No route within/);
assert.throws(()=>createPractice({start:[],target:[1,1,1,1,1,1,1,1],max:8,budget:7,insert:true}),/12,000 states/);
assert.deepEqual(parsePracticeWord('−1, +2 3'),[-1,2,3]);
assert.deepEqual(parsePracticeWord('∅'),[]);
assert.throws(()=>parsePracticeWord('1 -4'));
assert.throws(()=>verifyCert([],{...cert,spec:{...spec,target:[-3]}}));
assert.throws(()=>verifyCert([],{...cert,states:[[1,3,-1],[1,1,-1],[3]]}),/differs/);
assert.throws(()=>verifyCert([],{...cert,moves:[{rule:'cancel',at:0}]}),/Illegal/);
const empty=createPractice({start:[-2,2],target:[],max:2,budget:1,insert:false});
assert.deepEqual(verifyCert([],makeCert(empty,[{rule:'cancel',at:0}])).states.at(-1),[]);
writeFileSync(new URL('../evidence/practice-proof.json',import.meta.url),JSON.stringify(cert,null,2)+'\n');
console.log(JSON.stringify({checks:'passed',portableCertificate:cert.format,shortest:l.par,emptyDestination:empty.par,searchCap:12000}));
