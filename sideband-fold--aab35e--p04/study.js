'use strict';

const {run} = require('./sideband');
const json = value => JSON.stringify(value,null,2) + '\n';
function csv(rows) {
  function field(v) {
    if (v === null || v === undefined) return '';
    const s=String(v);
    return /[",\n]/.test(s) ? '"' + s.replace(/"/g,'""') + '"' : s;
  }
  return rows.map(row=>row.map(field).join(',')).join('\n')+'\n';
}
function summary(a) {
  return {parameters:a.p, integerCycles:a.grid, trimEachEnd:a.trim, innerN:a.p.n-2*a.trim,
    nyquistHz:a.p.fs/2, nyquistBin:a.p.n%2===0 ? a.p.n/2 : null,
    binWidthHz:a.p.fs/a.p.n, terms:a.terms.map(({re,im,...metadata})=>metadata),
    fit:a.fit, rmse:a.errors};
}
function waveData(a) {
  const rows=[['sample','time_s','x_clean','x_observed','a_truth','hilbert_abs','fit_a','line_abs',
    'fft_real','fft_imag','carrier_real','carrier_imag','upper_real','upper_imag','lower_real','lower_imag']];
  a.t.forEach((t,j)=>rows.push([a.p.start+j,t,a.clean[j],a.x[j],a.truth[j],a.hilbert[j],
    a.fitted[j],a.line[j],a.z.re[j],a.z.im[j],...a.terms.flatMap(b=>[b.re[j],b.im[j]])]));
  return csv(rows);
}
function studyPlan() {
  const plan=[];
  function add(group,id,p) {plan.push({group,id,p});}
  for (const fm of [5,15,30]) add('hypothesis','primary-'+fm,{fm});
  for (let fm=1; fm<=40; fm++) {
    add('sweep','grid-'+fm,{fm});
    add('sweep','crop-'+fm,{fm,n:923,start:37});
  }
  for (const fm of [5,30]) {
    for (const fc of [20,20.25]) add('fixed_n','fixed-'+fm+'-'+fc,{fm,fc});
    for (const start of [0,37,89]) add('edge','edge-'+fm+'-'+start,{fm,n:923,start});
    for (const m of [0.1,0.6,0.9]) add('depth','depth-'+fm+'-'+m,{fm,m});
    for (const seed of [1,2,3,4,5,6,7,8]) add('noise','noise-'+fm+'-'+seed,{fm,seed,noise:0.08});
    for (const delta of [0,0.05,0.25,0.5]) add('mismatch','fit-'+fm+'-'+delta,{fm,fitFc:20+delta});
  }
  for (const delta of [0,0.1,Math.PI/2,Math.PI])
    add('dc','dc-'+delta.toFixed(4),{fm:20,pm:0.2+delta});
  add('rank','constant-envelope',{fm:0});
  add('rank','slow-envelope',{fm:0.001});
  return plan;
}
function profilePlot(rows) {
  const W=800,H=365,x=f=>65+(f-1)*704/39,y=e=>287-e*425;
  const colors=['#104a61','#bc451f'];
  const line=(x1,y1,x2,y2,stroke)=>'<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="'+stroke+'"/>';
  const label=(x,y,t,a='start')=>'<text x="'+x+'" y="'+y+'" text-anchor="'+a+'">'+t+'</text>';
  let graph='';
  for (const v of [0,0.1,0.2,0.3,0.4,0.5]) graph+=line(65,y(v),769,y(v),'#c4cdd2')+label(55,y(v)+5,v.toFixed(1),'end');
  for (const f of [1,5,10,15,20,25,30,35,40]) graph+=label(x(f),310,String(f),'middle');
  graph+=line(x(20),63,x(20),287,'#59616b')+label(x(20)+7,81,'DC at 20 Hz');
  ['grid','crop'].forEach((kind,i)=>{
    const r=rows.filter(item=>item.id.startsWith(kind+'-'));
    let points=r.map(item=>x(item.a.p.fm).toFixed(2)+','+y(item.a.errors.hilbert.all).toFixed(2)).join(' ');
    graph+='<polyline points="'+points+'" fill="none" stroke="'+colors[i]+'" stroke-width="2.4" '+(i?'stroke-dasharray="6 4"':'')+'/>';
  });
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+W+' '+H+'" role="img" aria-labelledby="title desc"><title id="title">Envelope RMSE as the lower sideband crosses DC</title><desc id="desc">Two traces compare the 1024-sample periodic record and a 923-sample crop beginning at sample 37. See sweep.csv for numerical values.</desc><rect width="100%" height="100%" fill="#fafaf7"/><g font-family="sans-serif" font-size="14" fill="#172f39">'+label(65,29,'Envelope RMSE · carrier 20 Hz')+line(440,24,473,24,colors[0])+label(480,29,'1 s periodic')+line(589,24,622,24,colors[1])+label(629,29,'923-sample crop')+graph+label(413,345,'Modulation frequency (Hz)','middle')+'</g></svg>\n';
}
function wavePlot(a) {
  const width=800, height=410, left=68,right=765;
  const last=Math.max(2,Math.min(a.p.n,Math.ceil(a.p.fs/Math.max(a.p.fm,a.p.fc/8)*3)));
  const signals=[a.truth.slice(0,last),a.hilbert.slice(0,last),a.fitted.slice(0,last)];
  const lo=Math.min(0,...signals.flat()), hi=Math.max(1,...signals.flat())*1.08;
  function trace(values,x,y,color,extra='') {
    // Retain complete traces for exported images; coordinates are device-independent.
    return '<polyline fill="none" stroke="'+color+'" '+extra+' points="'+values.map((v,j)=>
      x(j).toFixed(2)+','+y(v).toFixed(2)).join(' ')+'"/>';
  }
  const xt=j=>left+(right-left)*j/(last-1), yt=v=>186-(v-lo)/(hi-lo)*114;
  const errors=a.hilbert.map((v,j)=>v-a.truth[j]);
  const lim=Math.max(1e-10,...errors.map(Math.abs))*1.05;
  const xe=j=>left+(right-left)*j/(a.p.n-1), ye=v=>299-v*50/lim;
  const txt=(x,y,t)=>'<text x="'+x+'" y="'+y+'">'+t+'</text>';
  let g=txt(20,26,'Envelope estimates: '+a.p.fc+' Hz carrier, '+a.p.fm+' Hz modulation')+
    txt(68,56,'Truth (navy) · Hilbert (orange) · fitted (green dashed)')+
    txt(18,80,hi.toFixed(2))+txt(18,189,lo.toFixed(2));
  g+=trace(signals[0],xt,yt,'#153d57','stroke-width="4"')+
    trace(signals[1],xt,yt,'#c34519','stroke-width="2"')+
    trace(signals[2],xt,yt,'#188366','stroke-width="1.4" stroke-dasharray="6 4"');
  g+=txt(left,208,a.t[0].toFixed(4)+' s')+txt(690,208,a.t[last-1].toFixed(4)+' s');
  g+=txt(left,242,'Hilbert amplitude minus truth · full record')+
    txt(8,259,'+'+lim.toPrecision(2))+txt(8,351,'−'+lim.toPrecision(2));
  const trimX=xe(a.trim), endX=xe(a.p.n-1-a.trim);
  g+='<g fill="#e1e8e8"><rect x="'+left+'" y="249" width="'+(trimX-left)+'" height="100"/><rect x="'+endX+'" y="249" width="'+(right-endX)+'" height="100"/></g>'+
    '<line x1="'+left+'" y1="299" x2="'+right+'" y2="299" stroke="#a4b0b0"/>'+
    trace(errors,xe,ye,'#b63d16','stroke-width="1.35"')+
    txt(left,374,'Sample '+a.p.start)+txt(685,374,String(a.p.start+a.p.n-1))+
    txt(left,397,'Shading: '+a.trim+' samples removed at each end for inner RMSE');
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+width+' '+height+'" role="img"><title>Sampled envelope estimates and full-record error</title><rect width="100%" height="100%" fill="#fafaf7"/><g font-family="sans-serif" font-size="14" fill="#213540">'+g+'</g></svg>\n';
}

function caseFiles(p) {
  const a=run(p);
  return {'case.json':json(summary(a)), 'waves.csv':waveData(a), 'waves.svg':wavePlot(a)};
}

function studyFiles() {
  const results=studyPlan().map(({group,id,p})=>({group,id,a:run(p)}));
  const fields=['group','id','fs','n','start','fc','fm','pc','pm','m','noise','seed','trim','fitFc','fitFm',
    'grid','rank','condition','hilbert_all','hilbert_inner','fit_all','fit_inner','line_all','line_inner',
    'fft_vs_line_all','fft_vs_line_inner','signal_fit_all','signal_fit_inner'];
  const rows=results.map(({group,id,a})=>[group,id,...fields.slice(2,15).map(k=>a.p[k]),
    a.grid,a.fit.rank,a.fit.condition,...['hilbert','fit','line','fft_vs_line','signal_fit']
    .flatMap(k=>[a.errors[k].all,a.errors[k].inner])]);
  const raw=[['case','sample','time_s','truth','observed','hilbert','line','fitted']];
  for (const {id,a} of results.filter(r=>['grid-5','crop-5','grid-30','crop-30','noise-30-1'].includes(r.id))) {
    a.t.forEach((t,j)=>raw.push([id,a.p.start+j,t,a.truth[j],a.x[j],a.hilbert[j],a.line[j],a.fitted[j]]));
  }
  const main=results.filter(r=>r.group==='hypothesis').map(({id,a})=>({id,...summary(a),
    pass:(a.p.fm===30 ? a.errors.hilbert.all>0.1 : a.errors.hilbert.all<1e-10) &&
      a.fit.rank===3 && a.errors.fit.all<1e-10}));
  return {'sweep.csv':csv([fields,...rows]),'observations.csv':csv(raw),
    'primary.json':json(main),'sweep.svg':profilePlot(results),
    'folded.svg':wavePlot(results.find(r=>r.id==='grid-30').a)};
}
module.exports={csv,summary,caseFiles,studyFiles,studyPlan};
