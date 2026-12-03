'use strict';

const {analytic,run,config,leastSquares}=require('./sideband');
const {directAnalytic,spike}=require('./v0');
function tests() {
  const records=[];
  function check(name,condition,observed) {
    if (!condition) throw Error(name+' failed: '+JSON.stringify(observed));
    records.push({test:name,observed});
  }
  const difference=(a,b)=>Math.max(...Array.from(a,(v,j)=>Math.abs(v-b[j])));
  const late=run({fc:347.71,fm:59.97,n:64,start:9999999});
  // Independently computed with rational cycles at three sample positions.
  const epochReference=[0.21477978548078278, -0.26506130532066574, -1.0853123719306417];
  check('Late epoch samples agree with rational phase reduction',
    [0,31,63].every((j,i)=>Math.abs(late.x[j]-epochReference[i])<1e-13),epochReference);
  const residual=Math.max(...late.x.map((sample,j)=>Math.abs(sample-late.terms.reduce((sum,t)=>sum+t.re[j],0))));
  check('Fractional carriers at a long epoch preserve sideband reconstruction',residual<1e-12 && late.errors.line.all<1e-12,{residual,line:late.errors.line.all});
  const v0=spike(); check('Independent literal DFT passes recorded thresholds',v0.every(r=>r.pass),v0.map(r=>r.rmse));
  let maxDft=0;
  for (const n of [8,9,10,17,31,32,63,64,97,101,102,127]) {
    const x=Array.from({length:n},(_,j)=>1+Math.cos(1.14*j+0.2)+0.3*Math.sin(2.52*j*j));
    const r=analytic(x), ref=directAnalytic(x);
    maxDft=Math.max(maxDft,difference(r.re,ref.re),difference(r.im,ref.im));
  }
  check('Complex FFT equals direct DFT on even, odd, prime and power-of-two records',maxDft<1e-11,maxDft);
  for (const [name,x] of [['DC',Array(64).fill(1)],['Nyquist',Array.from({length:64},(_,j)=>(-1)**j)]]) {
    const r=analytic(x), e=Math.max(difference(r.re,x),...Array.from(r.im,Math.abs));
    check(name+' gain one and no imaginary component',e<1e-12,e);
  }
  for (const fm of [5,15,30]) {
    const a=run({fm}), h=a.errors.hilbert.all, f=a.errors.fit.all;
    check('Primary at '+fm+' Hz',(fm<20 ? h<1e-10 : h>0.1) && f<1e-10 && a.fit.rank===3,
      {hilbert:h, fit:f, condition:a.fit.condition});
    const refIm=a.t.map((t,j)=>a.terms.reduce((v,q)=>v+q.im[j],0));
    const e=difference(a.z.im,refIm);
    check('Infinite-line reference agrees on grid at '+fm+' Hz',e<1e-11,e);
  }
  const cropped=run({fm:5,n:923,start:37}), folded=run({fm:30,n:923,start:37});
  check('Cropped separated spectra have finite-window error',cropped.errors.line.all<1e-10 &&
    cropped.errors.hilbert.all>0.01 && cropped.errors.hilbert.inner<0.003,cropped.errors.hilbert);
  check('Cropped reflected sideband retains interior error',folded.errors.hilbert.inner>0.1 &&
    folded.errors.fft_vs_line.inner<0.001,folded.errors.hilbert);
  const dc=run({fm:20,pm:0.2}), quadrature=run({fm:20,pm:0.2+Math.PI/2});
  check('DC phase boundary',dc.errors.hilbert.all<1e-10 && quadrature.errors.hilbert.all>0.2,
    [dc.errors.hilbert.all,quadrature.errors.hilbert.all]);
  const zero=run({fm:0});
  check('Constant modulation has rank one',zero.fit.rank===1 && zero.fit.condition===null && zero.errors.fit.all<1e-10,
    zero.fit.rank);
  const slow=run({fm:0.001});
  check('Slow modulation raises condition number',slow.fit.condition>1e6,slow.fit.condition);
  const col=[[1,1,0,2,1],[2,-1,1,3,1],[3,4,2,1,0]], want=[1.25,-0.3,0.5];
  const y=col[0].map((_,j)=>col.reduce((sum,row,k)=>sum+row[j]*want[k],0));
  const fit=leastSquares(col,y);
  check('Known coefficients on nonorthogonal columns',fit.rank===3 && difference(fit.coeff,want)<1e-12,fit.coeff);
  const noisy=run({noise:0.08}), same=run({noise:0.08}), other=run({noise:0.08,seed:43});
  check('Seed replays noise and changes across seeds',difference(noisy.x,same.x)===0 &&
    difference(noisy.x,other.x)>0.05,[noisy.errors.fit.all,other.errors.fit.all]);
  const wrong=run({fm:5,fitFc:20.25});
  check('Well-conditioned wrong-frequency fit fails',wrong.fit.condition<2 && wrong.errors.fit.all>0.3,wrong.errors.fit.all);
  for (const opts of [{fc:500,fm:12},{m:1},{fm:-1},{n:9.5},{seed:-1},{trim:0.5},{noise:NaN},{foo:3}]) {
    let rejected=false;
    try {config(opts);} catch {rejected=true;}
    check('Reject '+Object.keys(opts).join('/'),rejected,true);
  }
  return records;
}
module.exports={tests};
if (require.main===module) console.log(JSON.stringify(tests(),null,2));
