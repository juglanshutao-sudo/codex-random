import {problem, solve} from './solver.mjs';

export function study() {
  const runs = [];
  function pair(tag, nx, ny, field = 'mixed') {
    const p = problem(nx, ny, field);
    for (const method of ['jacobi', 'sor']) runs.push({tag, ...solve(p, {method})});
  }
  pair('coarse', 12, 8);
  pair('medium', 24, 16);
  pair('fine', 48, 32);
  runs.push({tag: 'loose', ...solve(problem(24,16), {tol: 1e-3})});
  pair('counterexample', 24, 16, 'midband');
  pair('unequal-spacing', 24, 32);

  const pick = (tag, method) => runs.find(r => r.tag === tag && r.result.method === method).result;
  const main = ['coarse','medium','fine'];
  const ratios = main.map(tag => pick(tag,'sor').updates / pick(tag,'jacobi').updates);
  const orders = [];
  for (const method of ['jacobi','sor']) {
    for (let i = 1; i < main.length; i++) {
      const order = Math.log2(pick(main[i-1],method).actual / pick(main[i],method).actual);
      orders.push({method, from: main[i-1], to: main[i], order});
    }
  }
  const tight = pick('medium','sor'), loose = pick('loose','sor');
  const residualGain = loose.residual / tight.residual, errorGain = loose.actual / tight.actual;
  const solved = main.every(tag => ['jacobi','sor'].every(m => pick(tag,m).status === 'converged'));
  const checks = {
    H1: {passed: solved && ratios.every(r => r <= 0.5), ratios},
    H2: {passed: solved && orders.every(o => o.order >= 1.7 && o.order <= 2.3), orders},
    H3: {passed: [loose,tight].every(r => r.status === 'converged') && residualGain >= 1e5 && errorGain < 2, residualGain, errorGain},
    midband: {jacobiSweeps: pick('counterexample','jacobi').sweeps, sorSweeps: pick('counterexample','sor').sweeps}
  };
  return {runs, checks};
}

// Post-protocol sweep: keep the same solve/stop policy as the registered trials.
export function sensitivity() {
  const rows = [];
  for (const [nx, ny] of [[12, 8], [24, 16], [24, 32]]) {
    for (const field of ['mixed', 'midband']) {
      const p = problem(nx, ny, field);
      const weights = [
        ['gauss-seidel', 1], ['below', p.optimalOmega - 0.05],
        ['spectral', p.optimalOmega], ['above', p.optimalOmega + 0.05],
      ];
      for (const tol of [1e-3, 1e-10]) {
        for (const [setting, omega] of weights) {
          const {result} = solve(p, {omega, tol});
          rows.push({setting, ...result, gapToGridError: Math.abs(result.actual - result.gridError)});
        }
      }
    }
  }
  return rows;
}
