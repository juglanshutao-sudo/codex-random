'use strict';

// A literal DFT of a real record: keep DC and even-N Nyquist once;
// add twice each positive-frequency coefficient, with inverse factor 1/N.
function directAnalytic(x) {
  const n = x.length;
  const re = Array(n).fill(0);
  const im = Array(n).fill(0);
  for (let k = 0; k <= Math.floor(n / 2); k++) {
    let a = 0, b = 0;
    const omega = 2 * Math.PI * k / n;
    for (let j = 0; j < n; j++) {
      a += x[j] * Math.cos(omega * j);
      b -= x[j] * Math.sin(omega * j);
    }
    const scale = (k === 0 || 2 * k === n ? 1 : 2) / n;
    for (let j = 0; j < n; j++) {
      const c = Math.cos(omega * j), s = Math.sin(omega * j);
      re[j] += scale * (a * c - b * s);
      im[j] += scale * (a * s + b * c);
    }
  }
  return {re, im};
}

function spike() {
  return [5, 15, 30].map(fm => {
    const n = 1024;
    const t = Array.from({length:n}, (_, j) => j / 1024);
    const a = t.map(s => 1 + 0.6 * Math.cos(2 * Math.PI * fm * s + 0.3));
    const x = t.map((s, j) => a[j] * Math.cos(2 * Math.PI * 20 * s + 0.2));
    const {re, im} = directAnalytic(x);
    const rmse = Math.sqrt(a.reduce((v, aj, j) =>
      v + (Math.hypot(re[j], im[j]) - aj) ** 2, 0) / n);
    return {fs:1024, n, start:0, fc:20, fm, m:0.6, pc:0.2, pm:0.3,
      rmse, threshold:fm === 30 ? '>0.1' : '<1e-10',
      pass:fm === 30 ? rmse > 0.1 : rmse < 1e-10};
  });
}

module.exports = {directAnalytic, spike};
if (require.main === module) console.log(JSON.stringify(spike(), null, 2));
