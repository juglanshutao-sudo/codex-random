const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const sourcePath = path.join(__dirname, '../src/tiles.js');
const source = fs.readFileSync(sourcePath, 'utf8');
const draw = vm.runInNewContext(source + '\nTileDraw', {TextEncoder});

const palette = [
  {code: 'A', name: '象牙白', hex: '#ece4d1'},
  {code: 'B', name: '孔雀绿', hex: '#347969'}
];
const result = {
  cells: [0, -1, 1, 1, 0, 1], base: [0, 0, 0, 1, 0, 1],
  used: [2, 3], missing: 1, reassigned: 1
};

test('chart labels preserve the row order and mark exactly one empty tile', () => {
  const svg = draw.svg(3, 2, result, palette, { mode: 'chart' });
  const labels = Array.from(svg.matchAll(/<text\b[^>]*>([^<]+)<\/text>/g), match => match[1]);
  assert.deepEqual(labels, ['A', '×', 'B', 'B', 'A', 'B']);
  assert.match(svg, /viewBox="0 0 30 20"/);
});

test('color isolation retains the construction code at every position', () => {
  const normal = draw.svg(3, 2, result, palette, {mode: 'chart'});
  const isolated = draw.svg(3, 2, result, palette, {mode: 'chart', highlight: 0});
  assert.notEqual(normal, isolated);
  assert.deepEqual(Array.from(isolated.matchAll(/<text\b[^>]*>([^<]+)<\/text>/g), match => match[1]),
    ['A', '×', 'B', 'B', 'A', 'B']);
});

test('changing the original assignment affects only the comparison print', () => {
  const original = {...result, base: result.cells.slice(), reassigned: 0};
  assert.equal(draw.svg(3, 2, result, palette), draw.svg(3, 2, original, palette));
  assert.notEqual(draw.svg(3, 2, result, palette, {mode: 'changes'}),
    draw.svg(3, 2, original, palette, {mode: 'changes'}));
});

test('Excel inventory export records zero balance, unlimited stock and the shortage', () => {
  const csv = draw.csv(result, palette, [2, null]);
  assert.equal(csv.charCodeAt(0), 0xFEFF);
  assert.deepEqual(csv.slice(1).trimEnd().split('\r\n'), [
    '代码,色名,HEX,实际用量,库存上限,余量',
    'A,象牙白,#ece4d1,2,2,0',
    'B,孔雀绿,#347969,3,不限,不限',
    '×,缺砖,,1,,'
  ]);
});

test('the export reference binds grid order, dimensions, palette and stock, including unused capacity', () => {
  const caps = [2, null];
  const id = draw.planId(3, 2, result, palette, caps);
  assert.match(id, /^TL1-[0-9A-F]{8}-[0-9A-F]{8}$/);
  assert.equal(id, draw.planId(3, 2, {...result, base: []}, palette, caps.slice()));
  assert.notEqual(id, draw.planId(3, 2, result, palette, [2, 30]));
  assert.notEqual(id, draw.planId(3, 2, result, palette, [2, 0]));
  assert.notEqual(id, draw.planId(2, 3, result, palette, caps));
  assert.notEqual(id, draw.planId(3, 2, {...result, cells: [...result.cells].reverse()}, palette, caps));
  assert.notEqual(id, draw.planId(3, 2, result, [palette[0], {...palette[1], hex:'#123456'}], caps));

  const options = {mode:'chart', planId:id};
  const svg = draw.svg(3, 2, result, palette, options);
  assert.ok(svg.includes('<title>' + id));
  assert.match(svg, /viewBox="0 0 30 20"/);
  const table = draw.csv(result, palette, caps, id).slice(1).trimEnd().split('\r\n');
  assert.equal(table[0].split(',').at(-1), '配砖单号');
  assert.ok(table.slice(1).every(row => row.split(',').at(-1) === id));
});
