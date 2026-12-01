const test = require('node:test');
const assert = require('node:assert/strict');
const M = require('./model.js');
const T = require('./telemetry.js');

function coordinates(d) {
  return [...d.matchAll(/[ML]([\d.\-]+),([\d.\-]+)/g)].map(m => [Number(m[1]), Number(m[2])]);
}

test('a near miss that rounds to the threshold stays visibly below it', () => {
  const run = M.solve([0,0,0,2,0,2,0,1]);
  assert.equal(run.valid, false);
  assert.equal(Number(run.finishCharge.toFixed(1)), M.reserve);
  assert.equal(T.finishReading(run.finishCharge), '＜400.0');
  assert.equal(T.finishReading(M.reserve), '400.0');
  assert.ok(T.card(run, M.solve(M.baseLevels)).includes('>＜400.0</text>'));
});

test('each charge curve uses all N+1 battery values at the shared track stations', () => {
  const width = 320, height = 140;
  const svg = {
    style: {}, setAttribute() {}, addEventListener() {}, querySelector() { return null; },
    getBoundingClientRect() { return {width, height}; }
  };
  const baseline = M.solve(M.baseLevels), run = M.solve(Array(8).fill(2));
  T.create(svg).update(run, baseline, 7);
  for (const [line, result] of [['current', run], ['baseline', baseline]]) {
    const path = svg.innerHTML.match(new RegExp('<path data-line="' + line + '" d="([^"]+)"'))[1];
    const xy = coordinates(path);
    assert.equal(xy.length, M.center.length + 1);
    xy.forEach(([x, y], i) => {
      assert.ok(Math.abs(x - (32 + (width-36)*result.distances[i]/M.trackLength)) <= .00501);
      assert.ok(Math.abs(y - (height-25 - (height-44)*result.charge[i]/M.capacity)) <= .00501);
    });
    assert.notEqual(xy[0][1], xy.at(-1)[1]);
  }
  assert.match(svg.innerHTML, /终点门槛 400 kJ/);
  assert.ok(svg.innerHTML.includes('冲线 ' + run.finishCharge.toFixed(1) + ' kJ'));
  const finish = svg.innerHTML.match(/data-finish-dot="" cx="([^"]+)" cy="([^"]+)"/);
  assert.equal(Number(finish[1]), width - 4);
  assert.ok(Math.abs(Number(finish[2]) - (height-25 - (height-44)*run.finishCharge/M.capacity)) <= .00501);
  const reserve = svg.innerHTML.match(/data-reserve="" d="M([\d.]+) [\d.]+H([\d.]+)"/);
  assert.ok(Number(reserve[1]) > width/2 && Number(reserve[2]) === width - 4);
});

test('the strategy card maps every sector edge and its selected motor level', () => {
  const run = M.solve([1,2,0,1,0,1,2,0]), baseline = M.solve(M.baseLevels);
  const svg = T.card(run, baseline, run.levels);
  const paths = [...svg.matchAll(/<path data-segment="(S\d\d)" d="([^"]+)" stroke="([^"]+)"/g)];
  assert.equal(paths.length, M.zones.length);
  M.zones.forEach((zone, k) => {
    const [, id, d, color] = paths[k];
    assert.equal(id, 'S0'+(k+1));
    assert.equal(color, ['#69c7ac','#f5c568','#ff7136'][run.levels[k]]);
    const xy = coordinates(d);
    assert.equal(xy.length, zone.end - zone.index + 1);
    xy.forEach(([x, y], step) => {
      const target = M.center[(zone.index + step) % M.center.length];
      assert.ok(Math.abs(x-target.x) <= .00501 && Math.abs(y-target.y) <= .00501);
    });
  });
});

test('valid and invalid strategy cards retain signed lap delta, finish reserve and every sector result', () => {
  const baseline = M.solve(M.baseLevels);
  for (const levels of [M.initial, Array(8).fill(2), Array(8).fill(0)]) {
    const run = M.solve(levels), svg = T.card(run, baseline, levels);
    M.zones.forEach((z, i) => {
      const row = svg.match(new RegExp('<g data-zone="(S0'+(i+1)+')" data-level="(\\d)">(.*?)</g>'));
      assert.equal(Number(row[2]), levels[i]);
      const values = [...row[3].matchAll(/<text\b[^>]*>([^<]+)<\/text>/g)].map(m => m[1]);
      assert.deepEqual(values, [
        row[1], z.name, ['保电','均衡','强推'][levels[i]], run.zones[i].used.toFixed(1),
        run.zones[i].recovered.toFixed(1), run.zones[i].time.toFixed(3)
      ]);
    });
    const delta = run.lap - baseline.lap;
    for (const value of [run.lap.toFixed(3), run.finishCharge.toFixed(1),
      (delta < 0 ? '−' : '+') + Math.abs(delta).toFixed(3), '最低余量 ' + M.reserve + ' kJ',
      '基准圈速 ' + baseline.lap.toFixed(3) + ' s', run.valid ? '达标' : '未达标']) {
      assert.ok(svg.includes('>'+value+'</text>'), value);
    }
    assert.doesNotMatch(svg, /<(?:script|image|foreignObject)\b|(?:href|src)=|NaN|Infinity/i);
  }
});
