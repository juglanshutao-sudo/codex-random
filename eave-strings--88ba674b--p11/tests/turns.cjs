const E=require('../synth.js'), assert=require('node:assert/strict');
for(const [start,end] of [[350,10],[10,350],[0,360],[180,180],[0,180]]){
  for(const distance of [1,2,48,-1,-2,-48]){
    for(const long of [false,true]){
      const s=E.example(),a=distance>0?24:72,b=a+distance;
      E.stroke(s,{i:a,deg:start},{i:b,deg:end},long);
      const clean=E.validate(JSON.parse(JSON.stringify(E.portable(s))));
      let d=E.arc(start,end);if(long)d+=d>0?-360:360;
      for(let j=0;j<=48;j++){
        const fraction=j/48,t=(a+fraction*distance)/6;
        const actual=E.sample(clean.wind,t,clean.turns)[1],expected=E.wrap(start+d*fraction);
        assert(Math.abs(E.arc(actual,expected))<.002);
      }
    }
  }
}
console.log('60 directed path cases passed at 49 playback positions each, including one-cell full circles.');
