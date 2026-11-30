const assert = require('node:assert/strict');
const test = require('node:test');
const { readFileSync } = require('node:fs');
const { runInNewContext } = require('node:vm');

function pages(exits) {
  return exits.map((destinations, index) => ({
    title: String(index + 1), body: '', art: 'none', tone: 'paper',
    choices: destinations.map(to => ({ label: String(to), to }))
  }));
}

function analyze(exits) {
  return require('../src/routes.js').analyze(pages(exits));
}

test('an isolated ending is unreachable and does not count as a story ending', () => {
  const result = analyze([[4], [], [4], [], [6], [7], [8], [5]]);
  assert.deepEqual(result, {
    reachable: [1, 4], unreachable: [2, 3, 5, 6, 7, 8], endings: [4], trapped: []
  });
});

test('a story with no endings traps the entire reachable route including its approach', () => {
  const result = analyze([[2], [3], [4], [3], [6], [5], [7], [8]]);
  assert.deepEqual(result, {
    reachable: [1, 2, 3, 4], unreachable: [5, 6, 7, 8], endings: [], trapped: [1, 2, 3, 4]
  });
});

test('an exit from a cycle makes every page in that cycle capable of ending', () => {
  const result = analyze([[2], [3], [2, 7], [], [], [], [8], []]);
  assert.deepEqual(result, {
    reachable: [1, 2, 3, 7, 8], unreachable: [4, 5, 6], endings: [8], trapped: []
  });
});

test('converging branches count their shared pages and ending only once', () => {
  const result = analyze([[5, 2], [7], [], [], [7], [], [8, 8], []]);
  assert.deepEqual(result, {
    reachable: [1, 2, 5, 7, 8], unreachable: [3, 4, 6], endings: [8], trapped: []
  });
});

test('a closed self-loop traps its branch while another branch still reaches an ending', () => {
  const result = analyze([[6, 2], [3], [3], [], [], [], [], []]);
  assert.deepEqual(result, {
    reachable: [1, 2, 3, 6], unreachable: [4, 5, 7, 8], endings: [6], trapped: [2, 3]
  });
});

test('all eight reachable pages and multiple endings are reported in page order', () => {
  const result = analyze([[8, 2], [3], [4, 5], [], [6], [7], [], []]);
  assert.deepEqual(result, {
    reachable: [1, 2, 3, 4, 5, 6, 7, 8], unreachable: [], endings: [4, 7, 8], trapped: []
  });
});

test('the standalone browser script can analyze a book whose cover is an ending', () => {
  const context = {};
  const source = readFileSync(require.resolve('../src/routes.js'), 'utf8');
  runInNewContext(source, context);
  const result = context.ForkRoutes.analyze(pages([[], [], [], [], [], [], [], []]));
  assert.deepEqual(Array.from(result.endings), [1]);
  assert.deepEqual(Array.from(result.trapped), []);
});
