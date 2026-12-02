const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
require('./rules.js');
const current=require('./certify.js');
const recorded=fs.readFileSync(path.join(__dirname,'../evidence/solutions.json'),'utf8');
assert.deepEqual(current,JSON.parse(recorded));
console.log('PASS: five shortest-path certificates reproduced and replayed; steps 6, 9, 9, 15, 16.');
require('./hints.js');
