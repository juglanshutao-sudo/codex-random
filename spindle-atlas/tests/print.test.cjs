const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const context = vm.createContext({});
for (const file of ['wheel.js', 'print.js']) {
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../src', file), 'utf8'), context);
}
const specimen = {
  id: 'test', bg: '#eee', ink: '#111', accent: '#933',
  name: '纸蛾', latin: 'Paper moth', number: '03',
  draw: () => '<circle r="1"/>',
};
const strip = [5, 1, 3, 7, 5, 9, 11, 3, 1, 4, 8, 2];

function makeSheet(spec = specimen) {
  return context.SA_printSheet(spec, strip);
}

test('a portrait A4 sheet holds a full 180 mm disk within its printable margins', () => {
  const sheet = makeSheet();
  const svg = sheet.match(/<svg\b[^>]*>/)[0];
  assert.match(svg, /width="210mm"/);
  assert.match(svg, /height="297mm"/);
  assert.match(svg, /viewBox="0 0 210 297"/);
  const wheel = sheet.match(/<g id="print-wheel" transform="translate\(([\d.]+) ([\d.]+)\) scale\(([\d.]+)\)">/);
  assert.ok(wheel);
  const [x, y, scale] = wheel.slice(1).map(Number);
  assert.equal(480 * scale, 180);
  assert.equal(x, 105);
  assert.ok(y - 90 >= 10 && y + 90 <= 287);
});

test('the same sheet embeds the edited strip in print mode and has a 50 mm calibration line', () => {
  const sheet = makeSheet();
  const figures = [...sheet.matchAll(/<g data-cell="(\d+)" data-pose="(\d+)"[^>]*><g transform="scale\(([-\d.]+) ([\d.]+)\)">/g)];
  assert.deepEqual(figures.map(figure => Number(figure[2])), strip);
  figures.forEach((figure, index) => {
    assert.equal(Number(figure[1]), index);
    assert.equal(Number(figure[3]), -Number(figure[4]), 'the printed figure is mirrored for viewing in a mirror');
  });
  const rule = sheet.match(/<line id="scale-50mm" x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)"\s*\/>/);
  assert.ok(rule);
  assert.equal(Number(rule[3]) - Number(rule[1]), 50);
  assert.equal(rule[2], rule[4]);
});

test('plate labels preserve XML characters as text in a self-contained document', () => {
  const sheet = makeSheet({ ...specimen, name: '墨 & 纸 <x>', latin: '</text><script>x</script>' });
  assert.match(sheet, /墨 &amp; 纸 &lt;x&gt;/);
  assert.match(sheet, /&lt;script&gt;x&lt;\/script&gt;/);
  assert.doesNotMatch(sheet, /<script\b|<a\b|<image\b|\bhref\s*=|<!DOCTYPE\b|@import/i);
});
