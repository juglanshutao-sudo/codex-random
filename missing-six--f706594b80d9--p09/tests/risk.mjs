import assert from 'node:assert/strict';
import {faces, eligible, coverage} from '../rules.mjs';
let checked=0;
for(let subset=1;subset<64;subset++) {
  const numbers=faces.filter(n => subset & (1 << (n-1)));
  for(const f of faces) {
    // A candidate is legal iff there is no other survivor on its closed interval to the die.
    const oracle=numbers.filter(n=>!numbers.some(k=>k!==n && k>=Math.min(n,f) && k<=Math.max(n,f)));
    assert.deepEqual(eligible(numbers,f),oracle);
    for(const n of numbers) assert.equal(coverage(numbers,n).includes(f),oracle.includes(n));
    checked++;
  }
}
assert.deepEqual(eligible([1,4,6],3),[1,4]);
console.log(checked+' / 378 survivor-set × die cases agree with the independent closed-interval oracle.');
