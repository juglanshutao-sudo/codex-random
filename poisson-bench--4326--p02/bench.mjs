import {problem, solve} from './solver.mjs';
import {study, sensitivity} from './study.mjs';

const help = `Poisson Bench · 残差之外
  node bench.mjs suite [--format summary|trace|checks]
  node bench.mjs sensitivity     # 松弛参数、误差平台与有限停止时机的探索性扫描
  node bench.mjs run [--grid NxM] [--field mixed|midband] [--method sor|jacobi]
                     [--tol 1e-10] [--cap 30000] [--omega NUMBER]
  suite 输出 CSV 或判据 JSON。run 默认 24x16 混合模、SOR，输出 JSON。
  单次计算达到扫数上限返回 2，同时保留实测结果。用重定向保存到文件。`;

function options(input, allowed) {
  const opts = Object.create(null);
  for (let i = 0; i < input.length; i += 2) {
    const key = input[i], val = input[i + 1];
    if (!allowed.includes(key) || val === undefined || val.startsWith('--') || key in opts)
      throw Error('Unknown, missing or repeated option: ' + key);
    opts[key] = val;
  }
  return opts;
}

function csv(rows) {
  const keys = Object.keys(rows[0]);
  console.log(keys.join(','));
  for (const row of rows) console.log(keys.map(k => row[k] ?? '').join(','));
}

function run(args) {
  const [command, ...pairs] = args;
  if ((!command || command === '--help') && !pairs.length) return console.log(help);
  if (command === 'sensitivity' && pairs.length === 0) return csv(sensitivity());
  if (command === 'suite') {
    const opts = options(pairs, ['--format']), format = opts['--format'] ?? 'summary';
    if (!['summary','trace','checks'].includes(format)) throw Error('Format must be summary, trace or checks.');
    const {runs, checks} = study();
    if (format === 'checks') return console.log(JSON.stringify(checks, null, 2));
    if (format === 'trace') return csv(runs.flatMap(({tag,result,trace}) =>
      trace.map(sample => ({tag, method: result.method, ...sample}))));
    return csv(runs.map(({tag,result}) => ({tag, ...result})));
  }
  if (command !== 'run') throw Error('Use suite, sensitivity (without options), or run. See --help.');
  const opts = options(pairs, ['--grid','--field','--method','--tol','--cap','--omega']);
  const grid = /^(\d+)x(\d+)$/.exec(opts['--grid'] ?? '24x16');
  if (!grid) throw Error('Grid must look like 24x16.');
  const settings = {method: opts['--method'] ?? 'sor'};
  for (const key of ['tol','cap','omega']) {
    if ('--'+key in opts) settings[key] = Number(opts['--'+key]);
  }
  const {result,trace} = solve(problem(Number(grid[1]), Number(grid[2]), opts['--field']), settings);
  console.log(JSON.stringify({result,trace}, null, 2));
  if (result.status === 'capped') process.exitCode = 2;
}

try { run(process.argv.slice(2)); }
catch (error) { console.error(error.message); process.exitCode = 1; }
