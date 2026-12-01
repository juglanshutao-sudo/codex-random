'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {booklet} = require('../src/export.js');
const create = options => booklet({name: '月神蛾', path: [0, 2, 0], pins: 4, ...options});

test('A4 and calibration geometry match real-world measurements', () => {
  const html = create();
  assert.match(html, /@page\{size:A4 portrait;margin:0\}/);
  assert.match(html, /width="194mm" height="194mm" viewBox="0 0 194 194"/);
  assert.match(html, /data-pin="001" cx="97\.000" cy="7\.000"/);
  assert.match(html, /data-pin="002" cx="187\.000" cy="97\.000"/);
  assert.match(html, /data-pin="003" cx="97\.000" cy="187\.000"/);
  assert.match(html, /width="55mm" height="7mm" viewBox="0 0 55 7"/);
  assert.match(html, /d="M1 4h50M1 1v6m50 -6v6"/);
  assert.match(html, /0\.36 m/); // Two 180mm diameters.
});

test('page and row boundaries retain every ordered destination and carry pin', () => {
  const path = [0];
  for (let i = 1; i <= 615; i++) path.push((i * 37) % 96);
  const html = create({path, pins: 96});
  const rows = [...html.matchAll(/<tr><th scope="row">(\d+)–(\d+)<\/th><td class="carry">(\d+)<\/td>(.*?)<\/tr>/g)];
  const sequence = [];
  for (const [, from, end, fromPin, values] of rows) {
    assert.equal(+fromPin - 1, path[+from - 1]);
    const cells = [...values.matchAll(/data-step="(\d+)">(\d+)/g)];
    assert.equal(cells.length, +end - +from + 1);
    for (const [, step, pin] of cells) {
      sequence.push(+pin - 1);
      assert.equal(+step, sequence.length);
    }
  }
  assert.deepEqual(sequence, path.slice(1));
  assert.equal((html.match(/class="sheet route"/g) || []).length, 3);
  assert.match(html, /第 289–576 段/);
  assert.match(html, /第 577–615 段/);
  assert.match(html, /4 \/ 4/);
  const first = String(path[288] + 1).padStart(3, '0');
  assert.ok(html.includes('续接上页，线留在 <b>' + first + '</b>'));
});

test('exports a zero-step path, escapes supplied name and rejects corrupt sequences', () => {
  const html = create({name: '<img src=x onerror="bad">', path: [0]});
  assert.ok(!html.includes('<img'));
  assert.match(html, /&lt;img src=x onerror=&quot;bad&quot;&gt;/);
  assert.match(html, /仅含定位图/);
  assert.ok(!html.includes('class="sheet route"'));
  for (const path of [[], [1], [0, 0], [0, 4], [0, -1], [0, 1.5]]) {
    assert.throws(() => create({path}), RangeError);
  }
});
