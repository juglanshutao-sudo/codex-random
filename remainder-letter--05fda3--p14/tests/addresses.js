const assert = require('node:assert/strict');
const { addressIndex, read } = require('../engine');
let assignments=0, pairs=0;
for(let n=0; n<=6; n++) {
  for(let seed=0; seed<2**n; seed++) {
    const source=Array.from({length:n},(_,i)=>(seed>>i)&1?'甲':'乙').join('');
    const lists=new Map();
    // Lexicographic DFS: the red branch is ordered before the green branch.
    function enumerate(marks) {
      if(marks.length < n){enumerate([...marks,true]);enumerate([...marks,false]);return;}
      const key=read(source,marks).map(xs=>xs.map(x=>x.text).join('')).join('/');
      if(!lists.has(key))lists.set(key,[]);
      lists.get(key).push(marks);
    }
    enumerate([]);
    for(const [key,list] of lists){
      const index=addressIndex(source,...key.split('/'));
      assert.equal(index.count,BigInt(list.length));
      list.forEach((marks,i)=>{
        assert.deepEqual(index.at(BigInt(i+1)),marks);
        assert.equal(index.rank(marks),BigInt(i+1));
      });
      assert.throws(()=>index.at(0n),RangeError);
      assert.throws(()=>index.at(index.count+1n),RangeError);
      pairs++;assignments+=list.length;
    }
  }
}
assert.equal(addressIndex('甲乙','□','乙').count,0n);
assert.equal(addressIndex('□乙','□','乙').count,1n);
assert.throws(()=>addressIndex('甲乙','甲','乙').rank([false,true]),RangeError);
assert.equal(addressIndex('好','好','好').count,0n);
const big=addressIndex('夜'.repeat(100),'夜'.repeat(50),'夜'.repeat(50));
assert.equal(big.count,100891344545564193334812497256n);
for(const k of [1n,big.count/2n,big.count])assert.equal(big.rank(big.at(k)),k);
console.log('exact groups =',pairs,'; all ordered addresses checked =',assignments);
console.log('100 repeated 夜, 50 per poem; paths =',big.count.toString(),'; first, middle and last rank round-tripped');
console.log('literal wildcard, impossible lengths, invalid masks and out-of-range ranks verified');
