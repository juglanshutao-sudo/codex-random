'use strict';

const TAU = 2 * Math.PI;
const defaults = Object.freeze({fs:1024,n:1024,start:0,fc:20,fm:30,pc:0.2,pm:0.3,
  m:0.6,noise:0,seed:42,trim:0.1,fitFc:null,fitFm:null,fitPc:null,fitDelay:0});

function config(input = {}) {
  for (const key of Object.keys(input)) {
    if (!Object.hasOwn(defaults, key)) throw Error('Unknown parameter: ' + key);
  }
  const p = {...defaults, ...input};
  p.fitFc ??= p.fc;
  p.fitFm ??= p.fm;
  p.fitPc ??= p.pc;
  for (const [key, value] of Object.entries(p)) {
    if (!Number.isFinite(value)) throw Error(key + ' must be a finite number');
  }
  if (!Number.isInteger(p.n) || p.n < 8 || p.n > 16384) throw Error('n must be an integer in 8..16384');
  if (!Number.isInteger(p.start) || p.start < 0 || p.start > 1e7) throw Error('start must be an integer in 0..10000000 samples');
  if (!Number.isInteger(p.seed) || p.seed < 0 || p.seed > 0xffffffff) throw Error('seed must be a uint32');
  if (!(p.fs > 0 && p.fc > 0 && p.fm >= 0 && p.fc + p.fm < p.fs / 2))
    throw Error('require fs>0, fc>0, fm>=0, fc+fm strictly below fs/2 (Nyquist)');
  if (!(p.fitFc > 0 && p.fitFm >= 0 && p.fitFc + p.fitFm < p.fs / 2))
    throw Error('fitFc must be positive, fitFm nonnegative, and their sum below Nyquist');
  if (!(p.m > 0 && p.m < 1 && p.noise >= 0 && p.trim >= 0 && p.trim < 0.5))
    throw Error('require 0<m<1, noise>=0, 0<=trim<0.5');
  if (p.noise > 1e6 || Math.abs(p.pc) > 1e6 || Math.abs(p.pm) > 1e6 || Math.abs(p.fitPc) > 1e6 ||
      Math.abs(p.fitDelay*p.fs) > 1e7 ||
      !Number.isFinite((p.start + p.n) / p.fs)) throw Error('amplitude, phase or time outside numeric range');
  return p;
}

function radix(re, im, inverse = false) {
  const n = re.length;
  for (let i=1,j=0; i<n; i++) {
    let bit = n >> 1;
    while (j & bit) {j ^= bit; bit >>= 1;}
    j ^= bit;
    if (i < j) {
      [re[i], re[j]] = [re[j], re[i]];
      [im[i], im[j]] = [im[j], im[i]];
    }
  }
  for (let width=2; width<=n; width*=2) {
    const half = width / 2, angle = (inverse ? TAU : -TAU) / width;
    for (let k=0; k<half; k++) {
      const c = Math.cos(angle*k), s = Math.sin(angle*k);
      for (let i=k; i<n; i+=width) {
        const j=i+half, a=c*re[j]-s*im[j], b=s*re[j]+c*im[j];
        re[j]=re[i]-a; im[j]=im[i]-b; re[i]+=a; im[i]+=b;
      }
    }
  }
  if (inverse) for (let i=0; i<n; i++) {re[i]/=n; im[i]/=n;}
}

// Bluestein's chirp convolution preserves the DFT length of a cropped record.
function forward(real, imag) {
  const n = real.length;
  if ((n & (n-1)) === 0) {
    const re=Float64Array.from(real), im=Float64Array.from(imag);
    radix(re,im); return {re,im};
  }
  let size=1;
  while (size < 2*n-1) size*=2;
  const ar=new Float64Array(size), ai=new Float64Array(size);
  const br=new Float64Array(size), bi=new Float64Array(size);
  const chirp = j => Math.PI * (j*j % (2*n)) / n;
  for (let j=0; j<n; j++) {
    const a=chirp(j), c=Math.cos(a), s=Math.sin(a);
    ar[j]=real[j]*c+imag[j]*s; ai[j]=imag[j]*c-real[j]*s;
    br[j]=c; bi[j]=s;
    if (j) {br[size-j]=c; bi[size-j]=s;}
  }
  radix(ar,ai); radix(br,bi);
  for (let j=0; j<size; j++) {
    const r=ar[j]*br[j]-ai[j]*bi[j], i=ar[j]*bi[j]+ai[j]*br[j];
    ar[j]=r; ai[j]=i;
  }
  radix(ar,ai,true);
  const re=new Float64Array(n), im=new Float64Array(n);
  for (let j=0; j<n; j++) {
    const a=chirp(j), c=Math.cos(a), s=Math.sin(a);
    re[j]=ar[j]*c+ai[j]*s; im[j]=ai[j]*c-ar[j]*s;
  }
  return {re,im};
}

function analytic(x) {
  const n=x.length, spectrum=forward(x, new Float64Array(n));
  for (let k=0; k<n; k++) {
    const gain = k===0 || 2*k===n ? 1 : 2*k<n ? 2 : 0;
    spectrum.re[k] *= gain; spectrum.im[k] *= -gain;
  }
  const z=forward(spectrum.re, spectrum.im);
  return {re:z.re.map(v=>v/n), im:z.im.map(v=>-v/n)};
}

function gaussians(seed) {
  let state=seed >>> 0;
  function uniform() {
    state = (state + 0x6D2B79F5) >>> 0;
    let v=Math.imul(state ^ (state >>> 15), 1 | state);
    v ^= v + Math.imul(v ^ (v >>> 7), 61 | v);
    return (((v ^ (v >>> 14)) >>> 0) + 0.5) / 4294967296;
  }
  return () => Math.sqrt(-2*Math.log(uniform())) * Math.cos(TAU*uniform());
}

function dot(a,b) {
  let sum=0;
  for (let i=0; i<a.length; i++) sum+=a[i]*b[i];
  return sum;
}

// One-sided Jacobi SVD on three design columns; singular directions are
// dropped at N*eps*smax. No division by the carrier at its zero crossings.
function leastSquares(columns, x) {
  const b=columns.map(col=>Float64Array.from(col));
  const v=[[1,0,0],[0,1,0],[0,0,1]];
  for (let pass=0; pass<30; pass++) {
    let changed=false;
    for (const [p,q] of [[0,1],[0,2],[1,2]]) {
      const u=dot(b[p],b[p]), w=dot(b[q],b[q]), g=dot(b[p],b[q]);
      if (Math.abs(g) <= 8*Number.EPSILON*Math.sqrt(u*w)) continue;
      const tau=(w-u)/(2*g);
      const t=(tau>=0 ? 1 : -1)/(Math.abs(tau)+Math.hypot(1,tau));
      const c=1/Math.hypot(1,t), s=c*t;
      for (const matrix of [b,v]) {
        for (let j=0; j<matrix[p].length; j++) {
          const bp=matrix[p][j], bq=matrix[q][j];
          matrix[p][j]=c*bp-s*bq; matrix[q][j]=s*bp+c*bq;
        }
      }
      changed=true;
    }
    if (!changed) break;
  }
  const singular=b.map(col=>Math.sqrt(dot(col,col)));
  const largest=Math.max(...singular), cutoff=largest*x.length*Number.EPSILON;
  const coeff=[0,0,0];
  let rank=0;
  singular.forEach((s,k)=>{
    if (s<=cutoff) return;
    rank++;
    const weight=dot(b[k],x)/(s*s);
    for (let j=0; j<3; j++) coeff[j]+=v[k][j]*weight;
  });
  return {coeff, rank, condition:rank===3 ? largest/Math.min(...singular) : null,
    singular:singular.slice().sort((a,b)=>b-a), cutoff};
}

function rmse(a,b,trim=0) {
  let e=0;
  for (let j=trim; j<a.length-trim; j++) e+=(a[j]-b[j])**2;
  return Math.sqrt(e/(a.length-2*trim));
}

// Reduce the supplied decimal frequencies modulo one cycle before converting
// to binary64, so a late record origin retains its fractional cycle.
function decimalParts(value) {
  const [mantissa, exponent = "0"] = String(value).split("e");
  const [integer, fraction = ""] = mantissa.split(".");
  return [BigInt(integer + fraction), Number(exponent) - fraction.length];
}
function originCycles(frequency, sampleRate, start) {
  if (!start || !frequency) return 0;
  const [f, ef] = decimalParts(frequency);
  const [r, er] = decimalParts(sampleRate);
  const shift = ef - er;
  const numerator = BigInt(start)*f*(shift>0 ? 10n**BigInt(shift) : 1n);
  const denominator = r*(shift<0 ? 10n**BigInt(-shift) : 1n);
  const remainder = numerator % denominator;
  if (Number.isFinite(Number(denominator))) return Number(remainder)/Number(denominator);
  return Number((remainder << 60n)/denominator)/2**60;
}

function run(input = {}) {
  const p=config(input), n=p.n;
  const samples=Array.from({length:n},(_,j)=>p.start+j);
  const t=samples.map(j=>j/p.fs);
  // Remove whole cycles of the record origin before evaluating local phases.
  const origins = new Map([p.fc,p.fm,p.fitFc,p.fitFm].map(freq =>
    [freq, originCycles(freq,p.fs,p.start)]));
  const phase=(freq,j,phi=0)=>TAU*((origins.get(freq) || 0)+(freq/p.fs)*j)+phi;
  const modelPhase=(freq,j,phi=0)=>phase(freq,j,phi)+TAU*((freq*p.fitDelay)%1);
  const carrier=t.map((_,j)=>Math.cos(phase(p.fc,j,p.pc)));
  const truth=t.map((_,j)=>1+p.m*Math.cos(phase(p.fm,j,p.pm)));
  const clean=carrier.map((c,j)=>c*truth[j]);
  const random=gaussians(p.seed);
  const x=clean.map(y=>y+(p.noise ? p.noise*random() : 0));
  const terms=[['carrier',p.fc,1,p.pc],['upper',p.fc+p.fm,p.m/2,p.pc+p.pm],
    ['lower',p.fc-p.fm,p.m/2,p.pc-p.pm]].map(([name,freq,amp,phi])=>{
      // Sideband phases inherit the same recorded carrier/modulator origins.
      // Multiplying a separately rounded (fc ± fm) by a long epoch loses cycles.
      const origin = name === 'carrier' ? phase(p.fc,0,p.pc) :
        phase(p.fc,0,p.pc) + (name === 'upper' ? 1 : -1)*phase(p.fm,0,p.pm);
      const angles = t.map((_,j)=>p.start === 0 ? phase(freq,j,phi) : origin + TAU*(freq/p.fs)*j);
      const re=angles.map(angle=>amp*Math.cos(angle));
      const im=angles.map(angle=>Math.sign(freq)*amp*Math.sin(angle));
      return {name,signedHz:freq,observedHz:Math.abs(freq),
        kind:freq===0?'DC':freq<0?'reflected':'positive',amplitude:amp,phase:phi,re,im};
    });
  const lineRe=t.map((_,j)=>terms.reduce((s,b)=>s+b.re[j],0));
  const lineIm=t.map((_,j)=>terms.reduce((s,b)=>s+b.im[j],0));
  const line=lineRe.map((r,j)=>Math.hypot(r,lineIm[j]));
  const z=analytic(x);
  const hilbert=Array.from(z.re,(r,j)=>Math.hypot(r,z.im[j]));
  const cc=t.map((_,j)=>Math.cos(modelPhase(p.fitFc,j,p.fitPc)));
  const cm=t.map((_,j)=>Math.cos(modelPhase(p.fitFm,j)));
  const sm=t.map((_,j)=>Math.sin(modelPhase(p.fitFm,j)));
  const fit=leastSquares([cc,cm.map((v,j)=>v*cc[j]),sm.map((v,j)=>v*cc[j])],x);
  const fitted=cm.map((c,j)=>fit.coeff[0]+fit.coeff[1]*c+fit.coeff[2]*sm[j]);
  const trim=Math.floor(p.trim*n);
  const pairs={hilbert:[hilbert,truth],fit:[fitted,truth],line:[line,truth],
    fft_vs_line:[hilbert,line],signal_fit:[fitted.map((a,j)=>a*cc[j]),x]};
  const errors=Object.fromEntries(Object.entries(pairs).map(([k,[a,b]])=>
    [k,{all:rmse(a,b),inner:rmse(a,b,trim)}]));
  const grid=[p.fc,p.fm].every(f=>Math.abs(n*(f/p.fs)-Math.round(n*(f/p.fs)))<1e-10);
  return {p,t,x,clean,truth,z,hilbert,line,fitted,terms,fit,errors,trim,grid};
}

module.exports={defaults,config,analytic,run,rmse,leastSquares};
