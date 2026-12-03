#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const crypto = require('node:crypto');
const {calculate} = require('./lib/batchwater.cjs');

const help = [
  'ssd-batchwater · aggregate moisture batch audit',
  'Usage: node batchwater.cjs FILE|- [--format json|csv] [--places 0..9]',
  'Outputs the report on stdout. Exit 0 all READY, 3 one or more HOLD, 2 invalid input or I/O.',
  'JSON keeps exact fractions; CSV includes one record per batch and bin.'
].join('\n');
const columns = [
  'case_id', 'input_sha256', 'mass_unit', 'batch', 'recipe', 'batched_at', 'scale', 'status', 'bin',
  'match', 'samples_json', 'absorption_pct', 'ssd_mass', 'dry_target', 'wet_mass', 'free_water',
  'bin_dry_residual', 'target_effective_water', 'required_water', 'meter_water', 'aggregate_plus_added',
  'dry_residual', 'effective_water_residual', 'wet_mass_exact', 'free_water_exact', 'required_water_exact',
  'meter_water_exact', 'diagnostics_json', 'next_ready_json'
];
function csvCell(x) {
  const s = String(x ?? '');
  return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}
function csv(report) {
  const rows = [columns];
  for (const b of report.batches) {
    for (const r of b.bins) {
      rows.push([report.case_id, report.input_sha256, report.mass_unit, b.batch, b.recipe, b.batched_at,
        b.scale, b.status, r.bin, r.match, JSON.stringify(r.samples), r.absorption_pct, r.ssd_mass.display,
        r.dry_target.display, r.wet_mass?.display, r.free_water?.display, r.dry_residual?.display,
        b.target_effective_water.display, b.required_water?.display, b.meter_water?.display,
        b.aggregate_plus_added?.display, b.dry_residual?.display, b.effective_water_residual?.display,
        r.wet_mass?.exact, r.free_water?.exact, b.required_water?.exact, b.meter_water?.exact,
        JSON.stringify(b.diagnostics), JSON.stringify(b.next_ready ?? null)]);
    }
  }
  return rows.map(row => row.map(csvCell).join(',')).join('\r\n') + '\r\n';
}
function parseJob(source) {
  const job = JSON.parse(source);
  // JSON.parse keeps only the last occurrence. An audit input with two rates is ambiguous.
  const containers = [];
  for (const token of source.matchAll(/"(?:\\[\s\S]|[^"\\])*"|[{}[\]]/g)) {
    const t = token[0];
    if (t === '{') containers.push(new Set());
    else if (t === '[') containers.push(null);
    else if (t === '}' || t === ']') containers.pop();
    else if (containers.at(-1)) {
      let next = token.index + t.length;
      while (next < source.length && ' \t\r\n'.includes(source[next])) next++;
      if (source[next] === ':') {
        const key = JSON.parse(t);
        const keys = containers.at(-1);
        if (keys.has(key)) throw Error('duplicate JSON member: ' + key);
        keys.add(key);
      }
    }
  }
  return job;
}
function main(argv) {
  if (argv.length === 1 && ['--help', '-h'].includes(argv[0])) {
    process.stdout.write(help + '\n');
    return 0;
  }
  let file = null, format = 'json', places = 3;
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--format') {
      format = argv[++i];
      if (!['json', 'csv'].includes(format)) throw Error('--format requires json or csv');
    } else if (arg === '--places') {
      const token = argv[++i];
      if (typeof token !== 'string' || !/^[0-9]$/.test(token)) throw Error('--places requires 0..9');
      places = Number(token);
    } else if (file === null && (!arg.startsWith('-') || arg === '-')) {
      file = arg;
    } else {
      throw Error('unexpected argument ' + arg + '\n' + help);
    }
  }
  if (file === null) throw Error(help);
  const raw = fs.readFileSync(file === '-' ? 0 : file);
  const source = new TextDecoder('utf-8', {fatal: true}).decode(raw);
  const report = calculate(parseJob(source), places);
  report.input_sha256 = crypto.createHash('sha256').update(raw).digest('hex');
  process.stdout.write(format === 'json' ? JSON.stringify(report, null, 2) + '\n' : csv(report));
  return report.batches.some(batch => batch.status === 'HOLD') ? 3 : 0;
}
if (require.main === module) {
  try { process.exitCode = main(process.argv.slice(2)); }
  catch (error) {
    process.stderr.write('ssd-batchwater: ' + error.message + '\n');
    process.exitCode = 2;
  }
}
module.exports = {csv, parseJob};
