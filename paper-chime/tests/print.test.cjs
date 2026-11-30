const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const source = path.resolve(__dirname, '../src/print.js');

function loadPrinter(browser = {}) {
  const context = vm.createContext({ window: browser });
  if (fs.existsSync(source)) {
    vm.runInContext(fs.readFileSync(source, 'utf8'), context);
  }
  assert.ok(context.ChimePrint, 'The offline script must expose ChimePrint');
  return context.ChimePrint;
}

function elements(svg, tag, className) {
  return [...svg.matchAll(new RegExp('<' + tag + '\\s+([^<>]+?)/?>', 'g'))]
    .map(match => Object.fromEntries([...match[1].matchAll(/([\w-]+)="([^"]*)"/g)]
      .map(([, key, value]) => [key, value])))
    .filter(element => element.class === className);
}

test('prints all 15 pitches at 2 mm spacing and each eighth note 4 mm apart', () => {
  const notes = Array.from({length: 15}, (_, pitch) => [0, pitch]);
  notes.push([1, 0], [31, 14]);
  const [sheet] = loadPrinter().pages({steps: 32, notes});
  assert.match(sheet, /<svg[^>]+width="297mm"[^>]+height="210mm"[^>]+viewBox="0 0 297 210"/);
  const holes = elements(sheet, 'circle', 'punch');
  assert.equal(holes.length, 17);
  const x = Math.min(...holes.map(hole => Number(hole.cx)));
  const chord = holes.filter(hole => Number(hole.cx) === x)
    .map(hole => Number(hole.cy)).sort((a, b) => a - b);
  assert.equal(chord.length, 15);
  assert.deepEqual(chord.map(y => y - chord[0]), [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28]);
  assert.ok(holes.some(h => Number(h.cx) === x + 4 && Number(h.cy) === chord[14]));
  assert.ok(holes.some(h => Number(h.cx) === x + 124 && Number(h.cy) === chord[0]));
  for (const pitch of ['C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4',
    'C5', 'D5', 'E5', 'F5', 'G5', 'A5', 'B5', 'C6']) {
    assert.ok(sheet.includes('>' + pitch + '<'), pitch);
  }
});

test('joins successive segments with 4 mm between step 32 and step 33', () => {
  const [sheet, extra] = loadPrinter().pages({steps: 64, notes: [[31, 0], [32, 0], [63, 14]]});
  assert.equal(extra, undefined);
  const cuts = elements(sheet, 'rect', 'cut');
  assert.equal(cuts.length, 2);
  const [first, second] = cuts;
  for (const cut of cuts) {
    assert.equal(Number(cut.height), 41);
    assert.ok(Number(cut.x) >= 10 && Number(cut.y) >= 10);
    assert.ok(Number(cut.x) + Number(cut.width) <= 287);
    assert.ok(Number(cut.y) + Number(cut.height) <= 200);
  }
  assert.ok(Number(first.y) + 41 < Number(second.y));
  const holes = elements(sheet, 'circle', 'punch');
  assert.equal(holes.length, 3);
  const firstHole = holes.find(hole => Number(hole.cy) < Number(second.y));
  const [afterJoin, lastHole] = holes.filter(hole => Number(hole.cy) > Number(second.y))
    .sort((a, b) => Number(a.cx) - Number(b.cx));
  const beforeSeam = Number(first.x) + Number(first.width) - Number(firstHole.cx);
  const afterSeam = Number(afterJoin.cx) - Number(second.x);
  assert.equal(beforeSeam, 2);
  assert.equal(afterSeam, 2);
  assert.equal(Number(firstHole.cy) - Number(first.y), Number(afterJoin.cy) - Number(second.y));
  assert.equal(Number(lastHole.cx) - Number(afterJoin.cx), 124);
  assert.match(sheet, />[^<]*接缝 A[^<]*</);
  assert.match(sheet, /1–32/);
  assert.match(sheet, /33–64/);
});

test('crops hidden steps and invalid pitches and prints a repeated hole only once', () => {
  const notes = [[0, 0], [0, 0], [31, 14], [-1, 1], [32, 1], [0, 15], [0, -1], [1.5, 3], null];
  const [sheet] = loadPrinter().pages({steps: 32, notes});
  const cuts = elements(sheet, 'rect', 'cut');
  assert.equal(cuts.length, 1);
  const holes = elements(sheet, 'circle', 'punch');
  assert.equal(holes.length, 2);
  const [cut] = cuts;
  for (const hole of holes) {
    assert.ok(Number(hole.cx) >= Number(cut.x) + 10);
    assert.ok(Number(hole.cx) <= Number(cut.x) + Number(cut.width) - 10);
    assert.ok(Number(hole.cy) >= Number(cut.y) + 6.5);
    assert.ok(Number(hole.cy) <= Number(cut.y) + 41 - 6.5);
  }
});

test('renders a physical 50 mm calibration rule and states the required print scale', () => {
  const [sheet] = loadPrinter().pages({steps: 32, notes: []});
  const [ruler] = elements(sheet, 'line', 'calibration');
  assert.equal(Number(ruler.x2) - Number(ruler.x1), 50);
  assert.equal(ruler.y2, ruler.y1);
  assert.match(sheet, /50 mm/);
  assert.match(sheet, /100%/);
});

test('escapes hostile titles for standalone XML and a browser print document', () => {
  const [sheet] = loadPrinter().pages({title: 'A<&">\u0000</title><script>x</script>', steps: 32, notes: []});
  assert.match(sheet, /A&lt;&amp;&quot;&gt;/);
  assert.doesNotMatch(sheet, /<script|\u0000/);
});

test('reports an unavailable or blocked preview to the caller', () => {
  assert.equal(loadPrinter({open: () => null}).open({steps: 32, notes: []}), false);
});
