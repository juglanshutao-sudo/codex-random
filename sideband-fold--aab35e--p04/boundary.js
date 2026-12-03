'use strict';

const {run,rmse}=require('./sideband');
const {csv}=require('./study');
const {directAnalytic}=require('./v0');

const columns=['fs','n','seconds','bin_hz','fc','fm','lower_signed_hz','lower_signed_bins',
  'pc','pm','phase_difference_pm_minus_pc','m','trim','drop_each_end','rank','condition',
  'fft_truth_all','fft_truth_inner','line_truth_all','line_truth_inner','fft_line_all','fft_line_inner','fit_truth_all'];

function boundaryPlot(records) {
  const colors=['#a83e17','#163f5b','#18755c'];
  const keys=['fft_truth_all','line_truth_all','fft_line_all'];
  const dashes=['','7 4','2 4'];
  const txt=(x,y,t,extra='')=>'<text x="'+x+'" y="'+y+'" '+extra+'>'+t+'</text>';
  const rule=(x1,y1,x2,y2,color)=>'<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="'+color+'"/>';
  let g=txt(55,34,'Resolving a 0.01 Hz lower sideband','font-size="23"')+
    txt(55,61,'128 samples/s   ·   20 Hz carrier   ·   phase difference π/2');
  ['FFT vs truth','Line vs truth','FFT vs line'].forEach((key,i)=>{
    const x=62+i*170;
    g+='<path d="M '+x+' 91 h 30" stroke-width="3" stroke="'+colors[i]+'" stroke-dasharray="'+dashes[i]+'"/>'+txt(x+37,96,key);
  });
  for (const [i,fm] of [19.99,20.01].entries()) {
    const data=records.filter(r=>r.fs===128 && r.fm===fm && r.phase_difference_pm_minus_pc===Math.PI/2);
    const left=67+i*430, right=left+345, y=v=>332-380*v, x=t=>left+Math.log10(t)/2*(right-left);
    g+=txt(left,130,'fm = '+fm+' Hz    /    lower '+(i?'−':'+')+'0.01 Hz','font-weight="bold"');
    for(const a of [0,0.1,0.2,0.3,0.4,0.5]) {
      g+=rule(left,y(a),right,y(a),'#d5dcdb')+txt(left-9,y(a)+4,a.toFixed(1),'text-anchor="end"');
    }
    for (const t of [1,5,10,25,50,100]) g+=txt(x(t),353,String(t),'text-anchor="middle"');
    for (const [j,key] of keys.entries()) {
      const points=data.map(r=>x(r.seconds).toFixed(2)+','+y(r[key]).toFixed(2)).join(' ');
      g+='<polyline fill="none" stroke="'+colors[j]+'" stroke-width="2.5" stroke-dasharray="'+dashes[j]+'" points="'+points+'"/>';
      for (const row of data) g+='<circle cx="'+x(row.seconds).toFixed(2)+'" cy="'+y(row[key]).toFixed(2)+'" r="2.3" fill="'+colors[j]+'"/>';
    }
  }
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 890 416" role="img" aria-labelledby="title desc"><title id="title">Finite-window and infinite-line envelope errors</title><desc id="desc">Both panels use the same RMSE scale and a logarithmic duration axis. Every marked point is a computed full-record RMSE. The curves meet different limits at 100 seconds.</desc><rect width="100%" height="100%" fill="#fafaf7"/><g fill="#1e3540" font-family="sans-serif" font-size="14">'+g+
    txt(445,382,'Observation duration, seconds (log scale)','text-anchor="middle"')+
    txt(445,405,'Vertical axis: full-record envelope RMSE in carrier peak-amplitude units','text-anchor="middle"')+'</g></svg>\n';
}

function boundaryFiles() {
  const records=[],samples=[['fm','sample','time_s','observed','truth','fft_abs','line_abs','estimate']];
  const independent=[];
  const phases=[0,0.1,Math.PI/4,Math.PI/2];
  for (const fs of [1024,128]) {
    for (const seconds of fs===1024?[1]:[1,5,10,25,50,75,100]) {
      for (const delta of fs===1024?[Math.PI/2]:phases) {
        for (const fm of [19.99,20.01]) {
          const a=run({fs,n:fs*seconds,fc:20,fm,pc:0.2,pm:0.2+delta});
          const lower=a.p.fc-fm;
          const row=[fs,a.p.n,seconds,fs/a.p.n,a.p.fc,fm,lower,lower*seconds,a.p.pc,a.p.pm,
            delta,a.p.m,a.p.trim,a.trim,a.fit.rank,a.fit.condition,a.errors.hilbert.all,
            a.errors.hilbert.inner,a.errors.line.all,a.errors.line.inner,a.errors.fft_vs_line.all,
            a.errors.fft_vs_line.inner,a.errors.fit.all];
          records.push(Object.fromEntries(columns.map((key,k)=>[key,row[k]])));
          if (fs===1024) {
            const ref=directAnalytic(a.x);
            const amplitude=ref.re.map((r,j)=>Math.hypot(r,ref.im[j]));
            const agreement=rmse(amplitude,a.hilbert);
            if (agreement>1e-10) throw Error('direct DFT disagrees with fast transform');
            independent.push({fm,direct_dft_vs_fft:agreement,direct_dft_vs_truth:rmse(amplitude,a.truth)});
            for(let j=0;j<a.p.n;j++)samples.push([fm,j,a.t[j],a.x[j],a.truth[j],a.hilbert[j],a.line[j],a.fitted[j]]);
          }
        }
      }
    }
  }
  const short=records.filter(r=>r.fs===1024),resolved=records.filter(r=>r.seconds===100);
  const shortGap=Math.abs(short[0].fft_truth_all-short[1].fft_truth_all);
  const lineGap=Math.abs(short[0].line_truth_all-short[1].line_truth_all);
  const resolvedResidual=Math.max(...resolved.map(r=>r.fft_line_all));
  if (!(shortGap<1e-4 && lineGap>0.4 && short[0].line_truth_all<1e-10 &&
        resolved.length===8 && resolvedResidual<1e-9)) throw Error('near-DC paired hypothesis failed');
  const log={rows:records.length,sample_rows:samples.length-1,reference:independent,
    short_fft_rmse_difference:shortGap,short_line_rmse_difference:lineGap,
    long_max_fft_vs_line_rmse:resolvedResidual,criteria:{
      short_fft_difference_below:1e-4,short_line_difference_above:0.4,long_fft_vs_line_below:1e-9},
    status:'在声明范围内获得支持'};
  return {'boundary.csv':csv([columns,...records.map(r=>columns.map(k=>r[k]))]),
    'paired-samples.csv':csv(samples),'boundary.svg':boundaryPlot(records),
    'validation.json':JSON.stringify(log,null,2)+'\n'};
}
module.exports={boundaryFiles};
