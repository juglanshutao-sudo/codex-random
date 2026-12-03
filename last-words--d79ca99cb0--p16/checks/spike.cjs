const assert = require('node:assert/strict');
const G = require('../core.js');
const cases = [
  ['  Wake,  wake!\n\n\tdon’t go.  ','words','  Wake,  wake!\n\n\tdon’t go.  ',4],
  ['灯影|落在\n\n河|心。','marks','灯影落在\n\n河心。',4],
  ['e\u0301|和|👩‍🚀','marks','e\u0301和👩‍🚀',3],
  ['soft |green |sleeves','marks','soft green sleeves',3],
];
for (const [source,mode,expected,n] of cases) {
  const d=G.create(source,mode);
  assert.equal(G.validate(d).tokens.length,n);
  assert.equal(G.readings(JSON.parse(JSON.stringify(d))).terminal,expected);
  console.log(mode, n, JSON.stringify(expected));
}
for(const broken of ['e|\u0301','👩|‍🚀','烟||波']) assert.throws(()=>G.create(broken,'marks'));
console.log('PASS: 4 exact extractions, 3 invalid divisions rejected.');
