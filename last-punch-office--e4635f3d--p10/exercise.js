"use strict";
const assert=require("node:assert/strict"), E=require("./engine");
let games=0,convictions=0,examples=0;
for(let c=0;c<6;c++){
  const seen=new Set();
  for(let seed=0;seed<200;seed++){
    const s=E.create(c,seed);seen.add(s.key);
    const group=s.groups.find(g=>g[0]===s.key);
    assert(group.every(id=>E.table[id]===E.table[s.key]));
    assert.deepEqual(s.open.map(m=>E.table[s.key][m]),["0","1"]);
    while(E.survivors(s).length>1){
      const [a,b]=E.optimal(E.survivors(s),s.field).pair;
      E.query(s,a,b,0);assert.deepEqual(E.restore(E.save(s)),s);
      const rejected=s.log.at(-1).eliminated;
      for(const k of rejected){assert.notEqual(E.code(k,a,b),E.code(s.key,a,b));convictions++;}
    }
    assert(s.log.length<=s.budget);E.sign(s,E.survivors(s)[0]);
    const people=E.passengers(s);
    assert.equal(new Set(people).size,3);assert(people.every(m=>E.reserves[s.field].includes(m)));
    assert(people.every(m=>![...s.open,...s.log.flatMap(q=>[q.a,q.b])].includes(m)));
    const answers=people.map(m=>Number(E.table[s.key][m]));assert.equal(new Set(answers).size,2);
    E.finish(s,answers);assert(E.verdict(s).win);assert.deepEqual(E.restore(E.save(s)),s);games++;
    const wrong=E.create(c,seed);
    E.sign(wrong,E.survivors(wrong).find(id=>id!==wrong.key));
    assert(E.passengers(wrong).some(m=>E.table[wrong.key][m]!==E.table[wrong.choice][m]));examples++;
  }
  assert.equal(seen.size,E.classes(E.chapters[c][1]).length);
}
const s=E.create(2,3);
for(const input of [[1,1,0],[0,3,0],[-1,0,0],[0,1,8]])assert.throws(()=>E.query(s,...input));
E.query(s,0,1,0);assert.throws(()=>E.query(s,1,0,2));assert.equal(s.log.length,1);
for(const snap of [null,{}, {...E.save(s),choice:"_"},{...E.save(s),log:[[0,0,1]]},{...E.save(s),answers:[0,1,1]}])assert.throws(()=>E.restore(snap));
console.log(`${games} optimal games, all hidden classes; ${convictions} elimination witnesses; ${examples} wrong signatures each received a fresh counterexample. Input and save rejection verified.`);

const initial=E.create(0,1996);
assert.equal(E.strategy(E.survivors(initial),5,4,initial.field).groups,1);
assert(E.strategy(E.survivors(initial),...E.openingPair(initial),initial.field).groups>1);
E.sign(initial,"V");
assert(!E.passengers(initial).includes(4));
const old=E.legacyRecord({version:1,chapter:0,seed:1996,log:[],choice:"V",answers:[1,0,0]});
assert.deepEqual(E.passengers(old),[19,4,7]);
assert.throws(()=>E.restore({version:1,chapter:0,seed:1996,log:[],choice:null,answers:null}));
console.log("1996: V1 archive retains [19,4,7]; certified V2+ deck yields "+E.passengers(initial).join(",")+". Fresh first proposal distinguishes both rules.");
