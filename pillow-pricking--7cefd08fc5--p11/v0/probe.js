// V0: independent four-bobbin paper exercise, before work-graph geometry.
const assert = require('node:assert/strict');
function braid(word, incoming) {
  let [a,b,c,d]=incoming;
  for(const move of word){
    if(move==='C') [b,c]=[c,b];
    else if(move==='T') [a,b,c,d]=[b,a,d,c];
    else throw Error('unknown move');
  }
  return [a,b,c,d].join('');
}
for(const [word,answer] of Object.entries({C:'ACBD',T:'BADC',CT:'CADB',CTC:'CDAB'})){
  assert.equal(braid(word,'ABCD'),answer);
  console.log(word, 'ABCD →', answer.slice(0,2), '|', answer.slice(2));
}
const first=braid('CT','ABCD');
const second=braid('CTC',first.slice(2)+'EF');
assert.equal(second,'EFDB');
console.log('Right outlet DB continues into the second station:', second);
