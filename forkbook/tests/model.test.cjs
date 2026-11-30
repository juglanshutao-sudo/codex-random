const test = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { runInNewContext } = require('node:vm');

function model() {
  return require('../src/model.js');
}

function draft() {
  return {
    version: 1,
    pages: Array.from({ length: 8 }, () => ({
      title: '小记', body: '石阶上的鸟影。', art: 'sparrow', tone: 'sage', choices: []
    }))
  };
}

function importPage(patch) {
  const book = draft();
  Object.assign(book.pages[3], patch);
  return model().parse(JSON.stringify(book)).pages[3];
}

test('a standalone browser script exposes the same editing API as Node', () => {
  const context = {};
  const source = readFileSync(require.resolve('../src/model.js'), 'utf8');
  runInNewContext(source, context);
  assert.equal(typeof context.FoldModel.parse, 'function');
  assert.equal(typeof context.FoldModel.fresh, 'function');
  assert.deepEqual(JSON.parse(JSON.stringify(context.FoldModel.fresh())), model().fresh());
});

test('new editions start with eight different written pages and share no mutable drafts', () => {
  const first = model().fresh();
  const second = model().fresh();
  assert.equal(first.version, 1);
  assert.equal(first.pages.length, 8);
  assert.equal(first.pages[0].title, '街角寻鸟');
  assert.equal(new Set(first.pages.map(page => page.title)).size, 8);
  assert.ok(first.pages.every(page => page.title && page.body));
  first.pages.forEach(page => { page.body = ''; });
  assert.ok(second.pages.every(page => page.body));
  assert.deepEqual(model().parse(JSON.stringify(second)), second);
});

test('the sample offers two routes at each fork and reaches three named endings', () => {
  const book = model().fresh();
  assert.deepEqual(book.pages.map(page => page.choices.map(choice => choice.to)),
    [[2, 3], [4, 5], [5, 4], [6, 7], [7, 8], [], [], []]);
  const endings = book.pages.slice(5);
  assert.deepEqual(endings.map(page => page.title), ['失而复得的一页', '两个人的签名', '五种笔迹']);
  book.pages[0].choices[0].label = '改写';
  assert.notEqual(model().fresh().pages[0].choices[0].label, '改写');
});

test('walking the uncut edges from the cover visits the pages in reading order', () => {
  const sheet = model().sheet;
  assert.deepEqual(sheet.map(row => row.length), [4, 4]);
  assert.equal(sheet[1][3], 1);
  assert.equal(sheet[1][2], 8);
  assert.deepEqual(sheet.flat().sort((a, b) => a - b), [1, 2, 3, 4, 5, 6, 7, 8]);
  const positions = new Map();
  sheet.forEach((row, y) => row.forEach((page, x) => positions.set(page, [x, y])));
  for (let page = 1; page <= 8; page++) {
    const next = page % 8 + 1;
    const [x, y] = positions.get(page);
    const [nx, ny] = positions.get(next);
    assert.equal(Math.abs(x - nx) + Math.abs(y - ny), 1, `panels ${page} and ${next} share an edge`);
    if (y !== ny) assert.ok(x === 0 || x === 3, `page ${page} must not cross the slit`);
  }
});

test('accepts every supported illustration and paper tone', () => {
  for (const art of ['magpie', 'sparrow', 'swallow', 'leaf', 'none']) {
    for (const tone of ['paper', 'sage', 'rose']) {
      assert.deepEqual(importPage({ art, tone }), { ...draft().pages[3], art, tone });
    }
  }
});

test('empty fields, significant spaces and HTML-looking text round-trip as plain data', () => {
  const book = draft();
  book.pages[0].title = '';
  book.pages[0].body = '';
  book.pages[1].body = '  <b>窗外</b>\n\n鸟鸣  ';
  assert.deepEqual(model().parse(JSON.stringify(book)), book);
});

test('returns only the documented properties even when extra JSON keys are present', () => {
  const book = draft();
  book.style = 'large';
  book.pages[0].url = 'other';
  Object.defineProperty(book.pages[1], '__proto__', { value: { title: 'other' }, enumerable: true });
  assert.deepEqual(model().parse(JSON.stringify(book)), draft());
});

test('choices round-trip with trimmed labels, integer destinations, and no unknown keys', () => {
  const input = [{ label: '　🐦🐦🐦🐦 ', to: 4, url: 'other' }, { label: '<b>', to: 8 }];
  assert.deepEqual(importPage({ choices: input }).choices,
    [{ label: '🐦🐦🐦🐦', to: 4 }, { label: '<b>', to: 8 }]);
  assert.deepEqual(importPage({ choices: [{ label: '回', to: 1 }] }).choices, [{ label: '回', to: 1 }]);
  assert.deepEqual(importPage({ choices: [] }).choices, []);
});

test('rejects missing choices, too many choices, malformed labels and invalid destinations', () => {
  const valid = { label: '走', to: 8 };
  const badChoices = [
    undefined, null, {}, [valid, valid, valid], [null], [[]], ['走'], [{}],
    ...[undefined, null, 1, '', '　 ', '🐦🐦🐦🐦鸟', '两\n行', '走\r', '\u2028走', '两\u2029行']
      .map(label => [{ ...valid, label }]),
    ...[undefined, null, '1', true, 0, -1, 9, 1.5].map(to => [{ ...valid, to }])
  ];
  for (const choices of badChoices) {
    assert.throws(() => importPage({ choices }), /第\s*4\s*页/);
  }
});

test('counts UTF-16 units and normalizes line endings before applying length limits', () => {
  const title = '🐦'.repeat(8);
  const lines = ['鸟'.repeat(16), '🐦'.repeat(10), '枝'.repeat(15), '影'.repeat(18)];
  const expectedBody = lines.join('\n');
  assert.equal(expectedBody.length, 72);
  const imported = importPage({ title, body: lines.join('\r\n') });
  assert.equal(imported.title, title);
  assert.equal(imported.body, expectedBody);
  assert.equal(importPage({ body: '甲\r乙\r\n丙\n丁' }).body, '甲\n乙\n丙\n丁');
});

test('rejects malformed documents and unsupported versions with a Chinese explanation', () => {
  const book = draft();
  const badInputs = [
    undefined, book, '', 'this is not JSON', 'null', '[]', '42', '{}',
    JSON.stringify({ ...book, version: 2 }), JSON.stringify({ ...book, version: '1' }),
    JSON.stringify({ pages: book.pages }), JSON.stringify({ version: 1, pages: {} }),
    JSON.stringify({ ...book, pages: book.pages.slice(1) }),
    JSON.stringify({ ...book, pages: [...book.pages, book.pages[0]] })
  ];
  for (const value of badInputs) {
    assert.throws(() => model().parse(value), /[\u4e00-\u9fff]/);
  }
});

test('rejects malformed pages and identifies their one-based position', () => {
  const invalidPages = [
    null, [], 'invalid', {}, { title: '只有标题' }, { ...draft().pages[0], body: null },
    { ...draft().pages[0], art: 'constructor' }, { ...draft().pages[0], tone: 'blue' },
    { ...draft().pages[0], title: 23 }, { ...draft().pages[0], title: '🐦'.repeat(8) + '鸟' },
    { ...draft().pages[0], title: '两\n行' }, { ...draft().pages[0], body: '🐦'.repeat(36) + '鸟' },
    { ...draft().pages[0], body: '\r\n\r\n\r\n\r\n' }
  ];
  for (const invalid of invalidPages) {
    const book = draft();
    book.pages[5] = invalid;
    assert.throws(() => model().parse(JSON.stringify(book)), /第\s*6\s*页/);
  }
});
