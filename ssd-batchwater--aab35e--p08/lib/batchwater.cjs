'use strict';

// An amount stays a rational until the display boundary, including repeating SSD/OD conversions.
class Q {
  constructor(n, d = 1n) {
    if (d <= 0n) throw Error('invalid rational denominator');
    let x = n < 0n ? -n : n, y = d;
    while (y) [x, y] = [y, x % y];
    this.n = n / x;
    this.d = d / x;
  }
  add(b) { return new Q(this.n * b.d + b.n * this.d, this.d * b.d); }
  sub(b) { return new Q(this.n * b.d - b.n * this.d, this.d * b.d); }
  mul(b) { return new Q(this.n * b.n, this.d * b.d); }
  div(b) { return new Q(this.n * b.d, this.d * b.n); }
  exact() { return this.d === 1n ? String(this.n) : this.n + '/' + this.d; }
  display(places) {
    const scale = 10n ** BigInt(places);
    const magnitude = this.n < 0n ? -this.n : this.n;
    const units = (2n * magnitude * scale + this.d) / (2n * this.d);
    const digits = String(units).padStart(places + 1, '0');
    const unsigned = places ? digits.slice(0, -places) + '.' + digits.slice(-places) : digits;
    return this.n < 0n && units ? '-' + unsigned : unsigned;
  }
}
const zero = new Q(0n), one = new Q(1n), hundred = new Q(100n);

function requireThat(ok, message) {
  if (!ok) throw new Error(message);
}
function decimal(value, path, positive = false) {
  requireThat(typeof value === 'string' && /^(0|[1-9]\d{0,11})(\.\d{1,9})?$/.test(value),
    path + ' must be a nonnegative decimal string (12 integer, 9 fractional digits max)');
  const [whole, part = ''] = value.split('.');
  const q = new Q(BigInt(whole + part), 10n ** BigInt(part.length));
  requireThat(!positive || q.n > 0n, path + ' must be positive');
  return q;
}
function shape(o, path, required, optional = []) {
  requireThat(o && typeof o === 'object' && !Array.isArray(o), path + ' must be an object');
  for (const key of required) requireThat(Object.hasOwn(o, key), path + '.' + key + ' is required');
  for (const key of Object.keys(o)) requireThat(required.includes(key) || optional.includes(key),
    path + '.' + key + ' is unknown');
}
function id(value, path) {
  requireThat(typeof value === 'string' && /^[\p{L}\p{N}][\p{L}\p{N}./_: -]{0,79}$/u.test(value)
    && value === value.trim(), path + ' invalid identifier');
  return value;
}
function rows(value, path, empty = false) {
  requireThat(Array.isArray(value) && (empty || value.length), path + ' must be ' + (empty ? 'an array' : 'a nonempty array'));
  return value;
}
function insertUnique(map, key, val, path) {
  requireThat(!map.has(key), path + ' duplicates ' + key);
  map.set(key, val);
}
function instant(value, path) {
  const match = typeof value === 'string' && /^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(?:\.(\d{1,3}))?(Z|([+-])(\d\d):(\d\d))$/.exec(value);
  requireThat(match, path + ' must be an ISO timestamp with seconds and explicit zone');
  const [, year, month, day, h, m, s, , , , oh, om] = match;
  const stamp = Date.parse(value);
  const noon = new Date(year + '-' + month + '-' + day + 'T12:00:00Z');
  requireThat(Number.isFinite(stamp) && Number.isFinite(noon.valueOf()) && noon.getUTCDate() === Number(day)
    && +h <= 23 && +m <= 59 && +s <= 59 && (!oh || (+oh <= 14 && +om <= 59 && (+oh < 14 || +om === 0))),
    path + ' invalid calendar time or offset');
  return stamp;
}
function readJob(job) {
  shape(job, '$', ['schema', 'case_id', 'mass_unit', 'moisture_basis', 'absorption_basis',
    'max_sample_age_minutes', 'recipes', 'samples', 'batches']);
  requireThat(job.schema === 'ssd-batchwater/1', 'unsupported schema');
  id(job.case_id, 'case_id');
  requireThat(['kg', 'lb'].includes(job.mass_unit), 'mass_unit must be kg or lb');
  requireThat(job.moisture_basis === 'total_water_over_oven_dry', 'moisture_basis must be total_water_over_oven_dry');
  requireThat(job.absorption_basis === 'absorbed_water_over_oven_dry', 'absorption_basis must be absorbed_water_over_oven_dry');
  const maxAge = job.max_sample_age_minutes;
  requireThat(maxAge === null || (Number.isSafeInteger(maxAge) && maxAge >= 0 && maxAge <= 10000000),
    'max_sample_age_minutes must be null or an integer in 0..10000000');
  const recipes = new Map(), allBins = new Set(), sampleIds = new Map(), byBin = new Map();
  for (const [i, recipe] of rows(job.recipes, 'recipes').entries()) {
    const p = 'recipes[' + i + ']';
    shape(recipe, p, ['id', 'effective_water', 'bins']);
    const bins = new Map();
    for (const [j, line] of rows(recipe.bins, p + '.bins').entries()) {
      const b = p + '.bins[' + j + ']';
      shape(line, b, ['bin', 'ssd_mass', 'absorption_pct']);
      const name = id(line.bin, b + '.bin');
      insertUnique(bins, name, {ssd: decimal(line.ssd_mass, b + '.ssd_mass', true),
        absorption: decimal(line.absorption_pct, b + '.absorption_pct'), source: line}, b);
      allBins.add(name);
    }
    insertUnique(recipes, id(recipe.id, p + '.id'), {bins, water: decimal(recipe.effective_water, p + '.effective_water')}, p);
  }
  for (const [i, sample] of rows(job.samples, 'samples', true).entries()) {
    const p = 'samples[' + i + ']';
    shape(sample, p, ['id', 'bin', 'sampled_at', 'effective_at', 'total_moisture_pct'], ['released_at', 'valid_until']);
    insertUnique(sampleIds, id(sample.id, p + '.id'), true, p);
    requireThat(allBins.has(sample.bin), p + '.bin not found in any recipe');
    const measured = instant(sample.sampled_at, p + '.sampled_at');
    const effective = instant(sample.effective_at, p + '.effective_at');
    const released = Object.hasOwn(sample, 'released_at') ? instant(sample.released_at, p + '.released_at') : effective;
    const end = Object.hasOwn(sample, 'valid_until') ? instant(sample.valid_until, p + '.valid_until') : Infinity;
    requireThat(measured <= released && measured <= effective && end > effective, p + ' inconsistent sample time interval');
    const q = decimal(sample.total_moisture_pct, p + '.total_moisture_pct');
    const record = {source: sample, q, measured, effective, released, end};
    if (!byBin.has(sample.bin)) byBin.set(sample.bin, []);
    byBin.get(sample.bin).push(record);
  }
  for (const records of byBin.values()) records.sort((a,b) => a.effective - b.effective ||
    (a.source.id < b.source.id ? -1 : 1));
  const batchIds = new Map();
  const batches = rows(job.batches, 'batches').map((batch, i) => {
    const p = 'batches[' + i + ']';
    shape(batch, p, ['id', 'recipe', 'batched_at'], ['scale']);
    insertUnique(batchIds, id(batch.id, p + '.id'), true, p);
    requireThat(recipes.has(batch.recipe), p + '.recipe not found');
    return {source: batch, time: instant(batch.batched_at, p + '.batched_at'),
      scale: decimal(Object.hasOwn(batch, 'scale') ? batch.scale : '1', p + '.scale', true)};
  });
  return {recipes, batches, byBin, maxAge};
}

function asOf(records, when, maxAge) {
  let lo = 0, hi = records.length;
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    if (records[mid].effective <= when) lo = mid + 1;
    else hi = mid;
  }
  let end = lo;
  while (end > 0) {
    const effective = records[end - 1].effective;
    let start = end - 1;
    while (start > 0 && records[start - 1].effective === effective) start--;
    const group = records.slice(start, end).filter(r => r.released <= when);
    if (group.length) {
      const first = group[0];
      const conflicts = group.some(r => r.q.exact() !== first.q.exact() || r.measured !== first.measured || r.end !== first.end);
      if (conflicts) return {code: 'CONFLICT', group};
      if (when >= first.end) return {code: 'EXPIRED', group};
      if (maxAge !== null && when - first.measured > maxAge * 60000) return {code: 'STALE', group};
      return {code: 'MATCH', group};
    }
    end = start;
  }
  return {code: 'UNCOVERED', group: []};
}

// Only an effective or released sample can turn an unusable bin into a usable one.
// Expiry and aging can remove eligibility, but cannot restore it.
function futureInstants(records, when) {
  const instants = new Set(records.map(r => Math.max(r.effective, r.released)));
  return [...instants].filter(t => t > when).sort((a, b) => a - b);
}
function futureBin(records, when, maxAge) {
  const candidates = futureInstants(records, when);
  const matched = candidates.find(t => asOf(records, t, maxAge).code === 'MATCH');
  return {
    next_release_effective_at: candidates.length ? new Date(candidates[0]).toISOString() : null,
    next_available_at: matched === undefined ? null : new Date(matched).toISOString()
  };
}
// Recheck the complete recipe at every future time when known input can improve it.
function nextReady(recipe, byBin, when, maxAge, scale, places) {
  const changes = new Set();
  for (const bin of recipe.bins.keys()) {
    for (const t of futureInstants(byBin.get(bin) || [], when)) changes.add(t);
  }
  for (const t of [...changes].sort((a,b) => a-b)) {
    let required = recipe.water.mul(scale);
    const sources = [];
    for (const [bin, material] of recipe.bins) {
      const match = asOf(byBin.get(bin) || [], t, maxAge);
      if (match.code !== 'MATCH') break;
      const absorption = material.absorption.div(hundred);
      const dry = material.ssd.mul(scale).div(one.add(absorption));
      required = required.sub(dry.mul(match.group[0].q.div(hundred).sub(absorption)));
      sources.push({bin, sample_ids: match.group.map(r => r.source.id)});
    }
    if (sources.length === recipe.bins.size && required.n >= 0n) {
      return {at: new Date(t).toISOString(), meter_water: amount(required, places), bins: sources};
    }
  }
  return null;
}
function amount(value, places) { return {exact: value.exact(), display: value.display(places)}; }
function calculate(job, places = 3) {
  requireThat(Number.isInteger(places) && places >= 0 && places <= 9, 'places must be an integer in 0..9');
  const {recipes, batches, byBin, maxAge} = readJob(job);
  const qty = q => amount(q, places);
  const results = batches.map(({source, time, scale}) => {
    const recipe = recipes.get(source.recipe);
    const target = recipe.water.mul(scale);
    const lines = [], diagnostics = [];
    let solidDelta = zero, actualFree = zero, freeSum = zero, wetSum = zero;
    for (const [name, material] of recipe.bins) {
      const match = asOf(byBin.get(name) || [], time, maxAge);
      const ssd = material.ssd.mul(scale);
      const abs = material.absorption.div(hundred);
      const dry = ssd.div(one.add(abs));
      const line = {bin: name, ssd_mass: qty(ssd), absorption_pct: material.source.absorption_pct,
        dry_target: qty(dry), match: match.code, samples: match.group.map(r => ({
          ...r.source, released_at: r.source.released_at || r.source.effective_at,
          age_ms: time - r.measured})), wet_mass: null, free_water: null, dry_residual: null};
      lines.push(line);
      if (match.code !== 'MATCH') {
        const detail = {code: match.code, bin: name, sample_ids: match.group.map(r => r.source.id)};
        Object.assign(detail, futureBin(byBin.get(name) || [], time, maxAge));
        diagnostics.push(detail);
        continue;
      }
      const moisture = match.group[0].q.div(hundred);
      const wet = dry.mul(one.add(moisture));
      const free = dry.mul(moisture.sub(abs));
      const residual = wet.div(one.add(moisture)).sub(dry);
      line.wet_mass = qty(wet);
      line.free_water = qty(free);
      line.dry_residual = qty(residual);
      solidDelta = solidDelta.add(residual);
      wetSum = wetSum.add(wet);
      freeSum = freeSum.add(free);
      actualFree = actualFree.add(wet.sub(ssd));
    }
    const result = {batch: source.id, recipe: source.recipe, batched_at: source.batched_at,
      scale: scale.exact(), target_effective_water: qty(target), bins: lines, diagnostics,
      status: 'HOLD', required_water: null, meter_water: null, aggregate_plus_added: null,
      dry_residual: null, effective_water_residual: null};
    if (diagnostics.length) {
      result.next_ready = nextReady(recipe, byBin, time, maxAge, scale, places);
      return result;
    }
    const required = target.sub(freeSum);
    const waterDelta = required.add(actualFree).sub(target);
    requireThat(solidDelta.n === 0n && waterDelta.n === 0n, 'internal conservation failure at batch ' + source.id);
    result.required_water = qty(required);
    result.dry_residual = qty(solidDelta);
    result.effective_water_residual = qty(waterDelta);
    if (required.n < 0n) {
      diagnostics.push({code: 'NEGATIVE_WATER', excess: qty(zero.sub(required))});
      result.next_ready = nextReady(recipe, byBin, time, maxAge, scale, places);
      return result;
    }
    result.status = 'READY';
    result.meter_water = qty(required);
    result.aggregate_plus_added = qty(wetSum.add(required));
    return result;
  });
  return {schema: 'ssd-batchwater-report/1', case_id: job.case_id, mass_unit: job.mass_unit,
    moisture_basis: job.moisture_basis, absorption_basis: job.absorption_basis,
    max_sample_age_minutes: maxAge, display_places: places, batches: results};
}
module.exports = {calculate};
