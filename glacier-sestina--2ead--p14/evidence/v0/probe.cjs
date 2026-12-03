/* One decision, two genuinely distinct beneficiaries. Node, no dependencies. */
const assert = require('node:assert/strict');
const words = ['碗','槽','铃','绳','姓','灯'];
const rotate = row => [5,0,4,1,3,2].map(i => row[i]);
const rows = [words];
for (let i=1;i<6;i++) rows.push(rotate(rows[i-1]));
assert.deepEqual(rotate(rows[5]), words);
assert.equal(new Set(rows.map(row=>row.join(''))).size,6);
const next = {
  碗:['河｜我去敲寡婆的门，粥皮正盖着一只碗','冰川｜羊羔伸舌，我空着那半截木槽'],
  槽:['冰川｜我听见勺刮锅底，她把门闩上，收起碗','河｜我从一排乳齿下经过，羊倌添满了槽']
};
rows.forEach((row,i)=>console.log(i+1,row.join(' ')));
for(const choice of words.slice(0,2)) {
  const [first,second]=next[choice];
  assert.ok(first.endsWith('碗') && second.endsWith('槽'));
  assert.equal(next[choice].filter(line=>line.startsWith('河｜')).length,1);
  console.log('放走'+choice,first,second);
}
