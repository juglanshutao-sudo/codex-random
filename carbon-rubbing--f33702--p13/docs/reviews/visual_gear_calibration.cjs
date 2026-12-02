/* Independent analytic center-pixel check for a noise-controlled flat relief. */
const assert = require('node:assert/strict');
const path = require('node:path');
const R = require(path.resolve(process.argv[2],'engine.js'));
let checks=0;
for(const height of [0,0.25,0.75,1]){
  for(const pressure of [0.25,0.5,0.75,1]){
    const sheet=R.createSheet('whorl',11,81,81,()=>height);
    sheet.tooth.fill(255);
    const center=40+40*81;
    const grain=Math.min(1.6,(1-0.36+pressure*0.25)*2.4);
    const uptake=Math.min(0.80,0.24*(0.014+0.025*pressure+0.995*height)*grain*pressure);
    let expected=0;
    for(let rep=0;rep<21;rep++){
      expected+=Math.round((65535-expected)*uptake);
      R.dab(sheet,[500,500,pressure*1000],30);
      assert.equal(sheet.ink[center],expected);
      assert.equal(sheet.ink[0],0);
      checks++;
    }
  }
}
console.log(checks,'analytic repeats matched; distant pixel unaffected');
