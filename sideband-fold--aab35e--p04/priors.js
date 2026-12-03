'use strict';

const {run,rmse} = require('./sideband');
const {csv} = require('./study');

function priorFiles() {
  const base={fm:5,pc:0.2}, truth=run(base);
  const rows=[['change','delta_rad','fit_delay_s','fit_pc_rad','rank','condition','fit_rmse',
    'signal_residual_rmse','coefficient_scale_expected','rmse_expected','coefficient_max_error']];
  for (const delta of [0,Math.PI/6,Math.PI/3,Math.PI/2,Math.PI]) {
    for (const change of ['phase','time']) {
      const opts=change==='phase'?{fitPc:base.pc+delta}:{fitDelay:delta/(2*Math.PI*20)};
      const a=run({...base,...opts});
      if (a.x.some((v,j)=>v!==truth.x[j])) throw Error('the observed record must stay fixed');
      const scale=Math.cos(delta), pmModel=a.p.pm-2*Math.PI*a.p.fitFm*a.p.fitDelay;
      const expected=[scale,scale*a.p.m*Math.cos(pmModel),-scale*a.p.m*Math.sin(pmModel)];
      const error=Math.max(...expected.map((b,k)=>Math.abs(b-a.fit.coeff[k])));
      const estimate=Math.abs(1-scale)*Math.sqrt(1+a.p.m*a.p.m/2);
      if (error>1e-10 || Math.abs(a.errors.fit.all-estimate)>1e-10 || a.fit.rank!==3 ||
          Math.abs(a.fit.condition-Math.SQRT2)>1e-10) throw Error('phase/time analytic check failed');
      rows.push([change,delta,a.p.fitDelay,a.p.fitPc,a.fit.rank,a.fit.condition,a.errors.fit.all,
        a.errors.signal_fit.all,scale,estimate,error]);
    }
  }
  const cut=run({fs:97,n:31,start:31,fc:3,fm:2,pc:0,pm:0.3,trim:0.25});
  const trimRows=[['trim_fraction','drop_each_end','retained','hilbert_all','hilbert_inner','inner_minus_all']];
  const sampleRows=[['index','sample','truth','observed','fft_abs','squared_error']];
  for (const f of [0,0.05,0.1,0.15,0.2,0.25,0.3,0.4]) {
    const d=Math.floor(f*cut.p.n), e=rmse(cut.hilbert,cut.truth,d);
    trimRows.push([f,d,cut.p.n-2*d,cut.errors.hilbert.all,e,e-cut.errors.hilbert.all]);
  }
  if (!(Math.abs(cut.errors.hilbert.all-0.0746402034487619)<1e-11 &&
        Math.abs(cut.errors.hilbert.inner-0.0785672190293203)<1e-11))
    throw Error('central-crop counterexample changed');
  cut.t.forEach((_,j)=>sampleRows.push([j,cut.p.start+j,cut.truth[j],cut.x[j],cut.hilbert[j],
    (cut.hilbert[j]-cut.truth[j])**2]));
  const shift={fc:450,fm:45};
  const short=run(shift), late=run({...shift,start:9216000});
  const translation=rmse(short.hilbert,late.hilbert);
  if (translation>1e-12 || late.errors.hilbert.all>1e-10 || late.errors.line.all>1e-10)
    throw Error('whole-cycle epoch shift changed result');
  return {'phase.csv':csv(rows),'trim.csv':csv(trimRows),'trim-samples.csv':csv(sampleRows),
    'epoch.json':JSON.stringify({start:late.p.start,fs:late.p.fs,fc:late.p.fc,fm:late.p.fm,
      shifted_hilbert_rmse:late.errors.hilbert.all,shifted_line_rmse:late.errors.line.all,
      amplitude_translation_rmse:translation},null,2)+'\n'};
}
module.exports={priorFiles};
