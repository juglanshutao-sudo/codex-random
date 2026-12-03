const assert=require('node:assert/strict');
const {defaults,jobId}=require('../geometry.js');
const base=jobId(defaults);
const changes=Object.fromEntries(Object.keys(defaults).map(key=>{
  const mark=jobId({...defaults,[key]:defaults[key]+1});
  assert.notEqual(mark,base);
  return [key,mark];
}));
const reversed=Object.fromEntries(Object.entries(defaults).reverse());
assert.equal(jobId(reversed),base);
console.log(JSON.stringify({base,changes,reversed_key_order_matches:true},null,2));
