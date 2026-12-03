import assert from 'node:assert/strict';
function grow(a) {
  if (a.length === 5) return [a];
  return Array.from({length:Math.max(...a)+2},(_,k)=>grow([...a,k])).flat();
}
const patterns=grow([0]);
const canonical=a=>a.map(v=>[...new Set(a)].indexOf(v)).join('');
assert.equal(patterns.length,52);
assert.equal(new Set(patterns.map(canonical)).size,52);
for(const p of patterns) assert.equal(canonical(p),canonical(p.map(v=>93-v*7)));
console.log("patterns:",patterns.length,"group counts:",[1,2,3,4,5].map(n=>patterns.filter(p=>new Set(p).size===n).length));
console.log("all equal:",canonical([9,9,9,9,9]),"all distinct:",canonical([8,2,4,1,5]));
// Loudness risk in a naïve additive oscillator bank at a fixed peak.
for(const h of [[1],[1,.5,.33],[1,.2,.7,.17,.4]]){
 const s=Float64Array.from({length:24000},(_,i)=>h.reduce((a,b,k)=>a+b*Math.sin(2*Math.PI*220*(k+1)*i/24000),0)/h.reduce((a,b)=>a+b,0));
 console.log("partial count",h.length,"fixed-gain RMS",Math.sqrt(s.reduce((a,b)=>a+b*b,0)/s.length).toFixed(4));
}
