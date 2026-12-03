// Alternative raster direction on the identical scenes, plus 32-bit rounding-bin counts.
const phase = require(require('node:path').resolve(process.argv[2], 'phase.js'));
const assert = require('node:assert/strict');
function columnError(s) {
  const out = [];
  const w = s.width;
  for (let i = 0; i < s.wrapped.length; i++) {
    const parent = i >= w ? i-w : i-1;
    out[i] = i === 0 ? s.wrapped[i] : out[parent] + phase.wrap(s.wrapped[i]-s.wrapped[parent]);
  }
  return out.filter((v,i)=>v-s.truth[i]!==out[0]-s.truth[0]).length;
}
for(const amplitude of [0,40,80,120]){
  let row=0, col=0, quality=0, ties=0, qualityWins=0;
  for(let seed=1; seed<=32; seed++){
    const s=phase.scene({seed,amplitude});
    const score=policy=>phase.evaluate(s,phase.forest(s,policy)).wrong;
    const c=columnError(s), q=score('quality');
    col+=c; row+=score('scan'); quality+=q;
    qualityWins+=q<c; ties+=q===c;
  }
  console.log({amplitude,row,col,quality,qualityWinsVersusCol:qualityWins,tiesVersusCol:ties});
}
const amplitude=120;
const bin = k => {
  const states = 2**32;
  const ceiling = tick => Math.ceil((tick + amplitude)*states/(2*amplitude));
  return Math.min(states,ceiling(k+.5))-Math.max(0,ceiling(k-.5));
};
assert.equal(Array.from({length:241},(_,i)=>bin(i-120)).reduce((a,b)=>a+b),2**32);
console.log({roundingStates:[bin(-120),bin(0),bin(120)]});
