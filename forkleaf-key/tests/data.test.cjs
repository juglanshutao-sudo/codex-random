const assert = require('node:assert/strict');
const { existsSync, readFileSync } = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const { runInNewContext } = require('node:vm');

function loadData() {
  const filename = path.join(__dirname, '../src/data.js');
  assert.ok(existsSync(filename), 'the specimen data script is available');
  const context = { window: {} };
  runInNewContext(readFileSync(filename, 'utf8'), context, { filename });
  assert.ok(context.window.ForkData, 'the specimen data script registers ForkData');
  return JSON.parse(JSON.stringify(context.window.ForkData));
}

test('the printed plates and their visible traits match the answer matrix', () => {
  const { specimens, traits, matrix } = loadData();
  const plates = ['fern', 'poppy', 'ginkgo', 'clover', 'grass', 'cosmos', 'acorn', 'sprig'];
  const visible = {
    'petal-or-fruit': ['poppy', 'cosmos', 'acorn', 'sprig'],
    'closed-bud': ['poppy', 'cosmos'],
    'broad-blade': ['ginkgo', 'clover', 'acorn'],
    'fan-leaf': ['ginkgo'],
    'three-leaflets': ['clover'],
    'awned-spike': ['grass'],
    'multiple-flowers': ['cosmos'],
    'fruit-cup': ['acorn'],
    'narrow-entire-leaf': ['grass', 'sprig']
  };

  assert.deepEqual(specimens.map(({ id }) => id), plates);
  assert.deepEqual(traits.map(({ id }) => id).sort(), Object.keys(visible).sort());
  assert.equal(matrix.length, plates.length);
  for (const [row, plate] of plates.entries()) {
    assert.deepEqual(matrix[row], traits.map(({ id }) => Number(visible[id].includes(plate))), plate);
  }
});

test('eight plates can be solved in three probes, with longer singleton-first routes', () => {
  const { specimens, traits, matrix } = loadData();
  const rows = specimens.map((_, index) => index);
  function costs(candidates) {
    return traits.map((_, column) => {
      const no = candidates.filter((row) => matrix[row][column] === 0);
      const yes = candidates.filter((row) => matrix[row][column] === 1);
      if (no.length === 0 || yes.length === 0) return Infinity;
      return 1 + Math.max(depth(no), depth(yes));
    });
  }
  function depth(candidates) {
    return candidates.length === 1 ? 0 : Math.min(...costs(candidates));
  }
  assert.equal(depth(rows), 3);
  const fromFirstProbe = costs(rows);
  for (const id of ['fan-leaf', 'three-leaflets', 'awned-spike', 'multiple-flowers', 'fruit-cup']) {
    const cost = fromFirstProbe[traits.findIndex((trait) => trait.id === id)];
    assert.ok(Number.isFinite(cost) && cost > 3, id);
  }
});
