"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const {parse, inspect, enumerate} = require("./engine.js");
const read = name => fs.readFileSync(require("node:path").join(__dirname, name),"utf8");
const cases = JSON.parse(read("examples/cases.json"));
cases.dispatch = read("examples/dispatch.lp");
const expected = JSON.parse(read("evidence/clingo.json")).models;
const canonical = lists => lists.map(xs => xs.join(",")).sort();
for (const [name, text] of Object.entries(cases)) {
  const p = parse(text), result = enumerate(p);
  assert.deepEqual(canonical(result.models), canonical(expected[name]), name);
  for (const model of result.models) assert.equal(inspect(p,model).stable,true,name);
}
console.log("10 clingo 5.8.0 model collections matched; all returned answers replay stable.");
function powers(atoms) {
  return atoms.reduce((sets,a) => sets.concat(sets.map(s => [...s,a])),[[]]);
}
function oracle(rules, candidate) {
  // A stable candidate must satisfy its reduct and have no proper submodel.
  const active = rules.filter(r => r.neg.every(x => !candidate.includes(x)));
  const model = s => active.every(r => r.pos.some(x => !s.includes(x)) || (r.head !== null && s.includes(r.head)));
  return model(candidate) && !powers(candidate).some(s => s.length < candidate.length && model(s));
}
let seed = 712431, checked = 0, models = 0;
const certificateCounts = {least_model:0, proper_submodel:0, not_model:0};
function next(n) { seed = (Math.imul(seed,1664525) + 1013904223) >>> 0; return Math.floor(seed / 4294967296 * n); }
for (let i=0;i<600;i++) {
  const atoms = ["a","b","c","d"], definitions = [];
  for (let j=0,total=1+next(10);j<total;j++) {
    const head = [...atoms,null][next(5)], pos = atoms.filter(() => next(5) === 0), neg = atoms.filter(() => next(5) === 0);
    definitions.push({head,pos,neg});
  }
  const program = {atoms,rules:definitions.map((r,k) => ({...r,id:"R"+k,line:k+1}))};
  const want = [];
  for (const c of powers(atoms)) {
    const yes = oracle(definitions,c);
    const info = inspect(program,c);
    assert.equal(info.stable,yes,"seeded program "+i);
    const reduct = program.rules.filter(r => r.neg.every(x => !c.includes(x)));
    const broken = s => reduct.filter(r => r.pos.every(x => s.includes(x)) && !s.includes(r.head));
    const cert = info.minimality;
    certificateCounts[cert.kind]++;
    if (cert.kind === "proper_submodel") {
      assert.equal(broken(c).length, 0);
      assert.equal(broken(cert.subset).length, 0);
      assert.ok(cert.subset.every(x => c.includes(x)) && cert.subset.length < c.length);
      assert.deepEqual(cert.removed,c.filter(x => !cert.subset.includes(x)));
    } else if (cert.kind === "not_model") {
      assert.ok(broken(c).length);
      assert.deepEqual(cert.violatedRules.map(r => r.id),broken(c).map(r => r.id));
    } else {
      assert.equal(cert.kind,"least_model");
      assert.ok(yes);
    }
    if (yes) want.push(c);
    checked++;
  }
  assert.deepEqual(canonical(enumerate(program).models),canonical(want));
  models += want.length;
}
console.log("600 seeded programs / " + checked + " candidate checks agreed with strict-subset semantics (" + models + " stable).");
const x = parse("X: p :- p.\nY: q :- not p.");
assert.deepEqual(inspect(x,["p"]).unsupported[0].producers[0],{id:"X",line:1,blockedBy:[],missing:["p"]});
assert.equal(inspect(x,[]).extra[0].by[0].id,"Y");
const chain = inspect(parse("A: b :- a.\nB: a.\nC: c :- b.\nD: b :- a."),[]);
assert.deepEqual(chain.rounds.map(w => w.map(x => x.atom)),[["a"],["b"],["c"]]);
assert.deepEqual(chain.rounds[1][0].by.map(x=>x.id),["A","D"]);
const violated = inspect(parse("R: a :- a.\nC: :- a."),["a"]);
assert.deepEqual(violated.candidateViolations,[{id:"C",line:2}]);
assert.deepEqual(violated.closureViolations,[]);
assert.equal(enumerate(parse(":-.")).necessary,null);
assert.deepEqual(enumerate(parse("")).necessary,[]);
for (const text of ["a", "A.", "x | y.", "p(X).", "a :- b,.", "x. y.", "S: a.\nS: b.", "not.", ".", "a :- b :- c."])
  assert.throws(() => parse(text), /第 [12] 行/);
assert.throws(()=>inspect(x,["z"]),/未出现/);
assert.throws(()=>parse(" ".repeat(32769)),/32768/);
assert.throws(()=>parse("x.\n".repeat(161)),/160/);
const at = n => parse(Array.from({length:n},(_,i)=>"a"+i+".").join("\n"));
assert.equal(enumerate(at(12)).checked,4096);
assert.equal(enumerate(at(13)).status,"limit");
assert.equal(enumerate(at(13)).models,null);
assert.equal(inspect(at(13),at(13).atoms).stable,true);
console.log("Passed derivation witnesses, constraint scopes, syntax diagnostics, null/empty, rule/text and 12/13 atom boundaries.");

console.log("Rechecked each minimality certificate:", JSON.stringify(certificateCounts));
