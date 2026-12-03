const assert = require('node:assert/strict');
const { solve, read } = require('../engine.js');
let cases = 0;
const words = n => Array.from({length:2 ** n}, (_, value) =>
  Array.from({length:n}, (_, i) => (value >> i & 1) ? '甲' : '乙').join(''));
for (let n = 0; n <= 6; n++) {
  for (const source of words(n)) {
    const counts = new Map();
    for (let m = 0; m < 2 ** n; m++) {
      const pair = read(source, Array.from({length:n}, (_, i) => Boolean(m >> i & 1)));
      const key = pair.map(xs => xs.map(x => x.text).join('')).join('/');
      counts.set(key, (counts.get(key) || 0n) + 1n);
    }
    for (let k = 0; k <= n; k++) for (const a of words(k)) for (const b of words(n-k)) {
      assert.equal(solve(source, a, b).count, counts.get(a+'/'+b) || 0n);
      cases++;
    }
  }
}
const wrong = read('你走我留潮起灯灭', [true,true,false,false,false,false,true,true])
  .map(xs => xs.map(x=>x.text).join(''));
assert.equal(wrong[0], '你走灯灭');
assert.equal(solve('你走我留潮起灯灭','你走灯灭','我走潮起').count, 0n);
assert.equal(solve('人人人','人','人人').count, 3n);
console.log('exhaustive exact pairs =', cases, '; mismatches = 0');
console.log('single-side accepts 你走灯灭; actual remainder =',wrong[1],'; requested 我走潮起; dual count = 0');
console.log('人人人 -> 人/人人: positions 1, 2, 3; DP count = 3');
