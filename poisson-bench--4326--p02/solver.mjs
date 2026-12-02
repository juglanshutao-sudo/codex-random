// Fixed domain [0, 1.5] x [0, 1]; nx and ny count intervals.
export function problem(nx, ny, field = 'mixed') {
  for (const n of [nx, ny]) {
    if (!Number.isInteger(n) || n < 4 || n > 256)
      throw Error('Each grid dimension must be an integer from 4 to 256.');
  }
  if (!['mixed', 'midband'].includes(field)) throw Error('Field must be mixed or midband.');
  if (field === 'midband' && (nx % 2 || ny % 2))
    throw Error('The midband case requires two even interval counts.');
  const modes = field === 'mixed' ? [[1, 1, 1], [3, 2, 0.2]] : [[nx / 2, ny / 2, 1]];
  const ax = (nx / 1.5) ** 2, ay = ny ** 2, diag = 2 * (ax + ay);
  const stride = nx + 1, length = stride * (ny + 1);
  const rhs = new Float64Array(length), exact = new Float64Array(length);
  const discrete = new Float64Array(length);
  for (const [p, q, amplitude] of modes) {
    const lambda = (Math.PI * p / 1.5) ** 2 + (Math.PI * q) ** 2;
    const lambdaH = 4 * (ax * Math.sin(Math.PI * p / (2 * nx)) ** 2 +
                         ay * Math.sin(Math.PI * q / (2 * ny)) ** 2);
    for (let j = 1; j < ny; j++) {
      for (let i = 1; i < nx; i++) {
        const k = j * stride + i;
        const u = amplitude * Math.sin(Math.PI * p * i / nx) * Math.sin(Math.PI * q * j / ny);
        exact[k] += u;
        rhs[k] += lambda * u;
        discrete[k] += (lambda / lambdaH) * u;
      }
    }
  }
  const rho = (ax * Math.cos(Math.PI / nx) + ay * Math.cos(Math.PI / ny)) / (ax + ay);
  const optimalOmega = 2 / (1 + Math.sqrt(1 - rho * rho));
  let maxRhs = 0, gridError = 0;
  for (let k = 0; k < length; k++) {
    maxRhs = Math.max(maxRhs, Math.abs(rhs[k]));
    gridError = Math.max(gridError, Math.abs(discrete[k] - exact[k]));
  }
  return {nx, ny, field, ax, ay, diag, stride, rhs, exact, discrete, optimalOmega, maxRhs, gridError};
}

export function residual(p, u) {
  const {nx, ny, ax, ay, diag, stride, rhs} = p;
  let value = 0;
  for (let j = 1; j < ny; j++) {
    for (let i = 1; i < nx; i++) {
      const k = j * stride + i;
      const au = diag * u[k] - ax * (u[k - 1] + u[k + 1]) - ay * (u[k - stride] + u[k + stride]);
      value = Math.max(value, Math.abs(rhs[k] - au));
    }
  }
  return value / p.maxRhs;
}

function errors(p, u) {
  let actual = 0, algebraic = 0;
  for (let k = 0; k < u.length; k++) {
    actual = Math.max(actual, Math.abs(u[k] - p.exact[k]));
    algebraic = Math.max(algebraic, Math.abs(u[k] - p.discrete[k]));
  }
  return {actual, algebraic};
}

export function solve(p, {method = 'sor', tol = 1e-10, cap = 30000, omega} = {}) {
  if (!['sor', 'jacobi'].includes(method)) throw Error('Method must be sor or jacobi.');
  if (!(Number.isFinite(tol) && tol > 0 && tol < 1)) throw Error('Tolerance must be between 0 and 1.');
  if (!Number.isInteger(cap) || cap < 0 || cap > 100000) throw Error('Sweep cap must be an integer from 0 to 100000.');
  if (method === 'jacobi' && omega !== undefined) throw Error('Omega applies only to SOR.');
  const w = omega ?? p.optimalOmega;
  if (!(Number.isFinite(w) && w > 0 && w < 2)) throw Error('Omega must be between 0 and 2.');
  const {nx, ny, ax, ay, diag, stride, rhs} = p;
  let u = new Float64Array(rhs.length);
  let target = method === 'jacobi' ? new Float64Array(rhs.length) : u;
  let sweeps = 0, relResidual = residual(p, u), nextSample = 1;
  const trace = [{sweeps, residual: relResidual, ...errors(p, u)}];
  while (sweeps < cap && relResidual > tol) {
    for (let j = 1; j < ny; j++) {
      for (let i = 1; i < nx; i++) {
        const k = j * stride + i;
        const next = (rhs[k] + ax * (u[k-1] + u[k+1]) + ay * (u[k-stride] + u[k+stride])) / diag;
        target[k] = method === 'jacobi' ? next : u[k] + w * (next - u[k]);
      }
    }
    if (method === 'jacobi') [u, target] = [target, u];
    sweeps++;
    relResidual = residual(p, u);
    if (sweeps >= nextSample || sweeps === cap || relResidual <= tol) {
      trace.push({sweeps, residual: relResidual, ...errors(p, u)});
      nextSample = Math.max(sweeps + 1, Math.ceil(sweeps * 1.18));
    }
  }
  const unknowns = (nx - 1) * (ny - 1);
  const result = {field: p.field, nx, ny, method, omega: method === 'sor' ? w : null, tol, cap,
    status: relResidual <= tol ? 'converged' : 'capped', sweeps, unknowns,
    updates: sweeps * unknowns, residual: relResidual, ...errors(p, u), gridError: p.gridError};
  return {result, trace, u};
}
