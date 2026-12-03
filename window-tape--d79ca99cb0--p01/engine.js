'use strict';
const WindowTape = (() => {
  function checkCosts(costs) {
    if (!Array.isArray(costs) || costs.length < 1 || costs.length > 256 ||
        Array.from(costs).some(c => !Number.isInteger(c) || c < 1 || c > 128)) {
      throw new RangeError('需要 1–256 个阶段，每级成本须为 1–128 的整数。');
    }
  }

  function check(costs, k, w) {
    checkCosts(costs);
    if (!Number.isInteger(k) || k < 1 || k > costs.length ||
        !Number.isInteger(w) || w < 1 || w > costs.length) {
      throw new RangeError('快照与窗口数量须在 1 和链长之间。');
    }
  }

  function profile(kind, n = 64) {
    if (!['cluster','spikes','uniform','terminal'].includes(kind)) throw new RangeError('未知负载');
    return Array.from({length:n}, (_,i) => {
      if (kind === 'terminal' && i === n-1) return 128;
      if (kind === 'cluster' && i >= n / 4 && i < n / 2) return 16;
      if (kind === 'spikes' && i % 9 === 2) return 16;
      return 1;
    });
  }

  function shifted(costs, delta) {
    checkCosts(costs);
    const n = costs.length;
    return costs.map((_,i) => costs[((i - delta) % n + n) % n]);
  }

  function schedule(costs, k, w, policy) {
    check(costs, k, w);
    const n = costs.length;
    const prefix = [0];
    for (const cost of costs) prefix.push(prefix.at(-1) + cost);
    if (policy === 'even') return Array.from({length:k}, (_,s) => Math.floor(s*n/k));
    if (policy === 'quantile') {
      const starts = [0];
      for (let s=1; s<k; s++) {
        const target = s * prefix[n] / k;
        let best = starts.at(-1) + 1;
        for (let i=best+1; i<=n-(k-s); i++) {
          if (Math.abs(prefix[i]-target) < Math.abs(prefix[best]-target)) best = i;
        }
        starts.push(best);
      }
      return starts;
    }
    if (policy !== 'optimal') throw new RangeError('未知调度');
    const block = Array.from({length:n}, () => new Float64Array(n+1));
    for (let a=0; a<n; a++) {
      for (let b=a+1; b<=n; b++) {
        block[a][b] = prefix[b-1] - prefix[a] + block[a][Math.max(a,b-w)];
      }
    }
    let prev = new Array(n+1).fill(Infinity);
    prev[0] = 0;
    const parent = Array.from({length:k+1}, () => new Int32Array(n+1));
    for (let count=1; count<=k; count++) {
      const next = new Array(n+1).fill(Infinity);
      for (let b=count; b<=n; b++) {
        for (let a=count-1; a<b; a++) {
          const score = prev[a] + block[a][b];
          if (score < next[b]) { next[b] = score; parent[count][b] = a; }
        }
      }
      prev = next;
    }
    const starts = [];
    let b = n;
    for (let s=k; s>0; s--) { b=parent[s][b]; starts.unshift(b); }
    return starts;
  }

  // Optimize the partition for each allocation using only its forecast.
  function budgetSweep(actual, forecast, budget) {
    checkCosts(actual); checkCosts(forecast);
    if (actual.length !== forecast.length) throw new RangeError('真实与预测链长须一致。');
    const n=actual.length;
    if (!Number.isInteger(budget) || budget<2 || budget>2*n) throw new RangeError('总槽数超出范围。');
    const rows=[];
    for (let k=Math.max(1,budget-n); k<=Math.min(n,budget-1); k++) {
      const w=budget-k;
      const starts=schedule(forecast,k,w,'optimal');
      const expected=execute(forecast,starts,w);
      const observed=execute(actual,starts,w);
      rows.push({k,w,starts,expected:expected.terms,observed:observed.terms,peak:observed.peakSlots});
    }
    return rows;
  }

  function forwardStage(x, i, c, count) {
    let sum = 0;
    for (let j=1; j<=c; j++) {
      sum += Math.sin(j*x + 0.3*i)/j;
      if (count) count.terms++;
    }
    return x + (0.025/c)*sum;
  }

  function localDerivative(x,i,c) {
    let sum = 0;
    for (let j=1; j<=c; j++) sum += Math.cos(j*x + 0.3*i);
    return 1 + (0.025/c)*sum;
  }

  function evaluate(costs, input) {
    checkCosts(costs);
    return costs.reduce((x,c,i) => forwardStage(x,i,c),input);
  }

  function fullTape(costs,input=0.37) {
    checkCosts(costs);
    let x=input;
    const tape=[];
    costs.forEach((c,i) => { tape.push(x); x=forwardStage(x,i,c); });
    let grad=1;
    for (let i=costs.length-1; i>=0; i--) grad*=localDerivative(tape[i],i,costs[i]);
    return {value:x,gradient:grad};
  }

  function execute(costs, starts, w, input=0.37) {
    if (!Array.isArray(starts) || starts.length === 0) throw new RangeError('需要非空快照起点数组。');
    check(costs, starts.length, w);
    const n=costs.length;
    if (starts[0]!==0 || Array.from(starts).some((a,i)=>!Number.isInteger(a) || a>=n ||
        (i>0 && a<=starts[i-1]))) throw new RangeError('快照起点须从 0 起严格递增。');
    const snapshots=[];
    let x=input;
    for (let i=0; i<n; i++) {
      if (i===starts[snapshots.length]) snapshots.push(x);
      x=forwardStage(x,i,costs[i]);
    }
    const value=x;
    let gradient=1, peakLocal=0;
    const calls=new Array(n).fill(0);
    const counter={terms:0};
    const trace=[];
    for (let s=starts.length-1; s>=0; s--) {
      const a=starts[s];
      for (let end=starts[s+1] ?? n; end>a; end-=w) {
        const lo=Math.max(a,end-w);
        const window=[];
        const before=counter.terms;
        x=snapshots[s];
        for (let i=a; i<end; i++) {
          if (i>=lo) window.push(x);
          if (i<end-1) { x=forwardStage(x,i,costs[i],counter); calls[i]++; }
        }
        peakLocal=Math.max(peakLocal,window.length);
        for (let i=end-1; i>=lo; i--) {
          gradient*=localDerivative(window.pop(),i,costs[i]);
        }
        trace.push({start:a,lo,end,terms:counter.terms-before});
      }
    }
    return {value,gradient,calls,terms:counter.terms,peakLocal,
      peakSlots:snapshots.length+peakLocal,trace};
  }
  return {profile, shifted, schedule, execute, fullTape, evaluate, budgetSweep};
})();
if (typeof module !== 'undefined' && module.exports) module.exports=WindowTape;
