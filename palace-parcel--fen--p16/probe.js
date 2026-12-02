// V0: can a public lie-tolerant candidate set be resolved by two exact surveys?
const assert = require("node:assert/strict");
const destinations = [1, 2, 3, 4, 5, 6, 7, 8, 9];
const dist = (a,b) => Math.abs((a-1)%3-(b-1)%3) + Math.abs(Math.floor((a-1)/3)-Math.floor((b-1)/3));
const witnesses = [x=>dist(1,x)===2, x=>dist(9,x)===2, x=>x%2===1];
const pool = destinations.filter(x => witnesses.filter(f=>f(x)).length >=2);
assert.deepEqual(pool,[3,5,7]);
const answers = pool.map(x => [dist(1,x),dist(3,x)]);
assert.equal(new Set(answers.map(JSON.stringify)).size,3);
assert.equal(new Set(answers.map(a=>a[0])).size,1);
console.log(JSON.stringify({pool,distancesFrom1And3:answers,strongSurvey:3,wastedSurvey:1}));
