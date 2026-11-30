const test = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const vm = require("node:vm");
const model = require("../src/model.js");

function blankBook() {
  return {
    version: 1,
    pages: Array.from({ length: 8 }, () => ({
      title: "", body: "", theme: "ivory", motif: "none"
    }))
  };
}

test("a classic script exposes the same book format as the CommonJS API", () => {
  const script = readFileSync(require.resolve("../src/model.js"), "utf8");
  const browser = vm.createContext({});
  vm.runInContext(script, browser);
  const book = JSON.parse(JSON.stringify(browser.FoldModel.defaults()));
  assert.deepEqual(book, model.defaults());
  assert.equal(browser.FoldModel.valid(book), true);
  assert.deepEqual(JSON.parse(JSON.stringify(browser.FoldModel.cells())), model.cells());
});

test("the opening book and its eight written pages survive a JSON round trip", () => {
  const book = model.defaults();
  assert.equal(book.version, 1);
  assert.equal(book.pages.length, 8);
  assert.equal(book.pages[0].title, "夜蛾来信");
  assert.equal(book.pages[0].theme, "citrus");
  assert.equal(book.pages[0].motif, "moth");
  assert.ok(book.pages.every(page => page.title.trim() && page.body.trim()));
  const restored = JSON.parse(JSON.stringify(book));
  assert.deepEqual(restored, book);
  assert.equal(model.valid(restored), true);
});

test("editing a draft cannot change the starting book for a new draft", () => {
  const first = model.defaults();
  first.pages[0].title = "我的新书";
  first.pages.pop();
  assert.equal(model.defaults().pages[0].title, "夜蛾来信");
  assert.equal(model.defaults().pages.length, 8);
});

test("every supported theme and illustration can be restored on a blank page", () => {
  const book = blankBook();
  for (const motif of ["moth", "window", "lamp", "leaf", "moon", "flight", "seed", "none"]) {
    for (const theme of ["citrus", "ivory", "night"]) {
      Object.assign(book.pages[7], { motif, theme });
      assert.equal(model.valid(book), true);
    }
  }
});

test("field lengths agree with browser maxlength, including surrogate pairs", () => {
  const book = blankBook();
  const page = book.pages[3];
  page.title = "🌙".repeat(12);
  page.body = "月".repeat(98) + "🌙";
  assert.equal(model.valid(book), true);
  page.title += "。";
  assert.equal(model.valid(book), false);
  page.title = "";
  page.body += "。";
  assert.equal(model.valid(book), false);
});

test("restoring requires a recognized version and exactly eight actual pages", () => {
  const book = blankBook();
  for (const invalid of [
    null, "draft", [], {}, { ...book, version: "1" }, { ...book, version: 2 },
    { ...book, extra: true }, { ...book, pages: {} }, { ...book, pages: Array(8) },
    { ...book, pages: book.pages.slice(1) }, { ...book, pages: [...book.pages, book.pages[0]] }
  ]) {
    assert.equal(model.valid(invalid), false);
  }
});

test("restoring rejects missing, malformed, and unrecognized page fields", () => {
  const book = blankBook();
  const good = book.pages[2];
  for (const bad of [
    null, [], {}, { ...good, theme: "pink" }, { ...good, motif: "bee" },
    { ...good, title: 0 }, { ...good, body: null }, { ...good, hidden: true },
    { title: "", body: "", motif: "none" }, Object.create(good)
  ]) {
    book.pages[2] = bad;
    assert.equal(model.valid(book), false);
  }
});

test("on the open sheet each head points toward the horizontal center crease", () => {
  const cells = model.cells();
  assert.equal(cells.length, 8);
  for (const [position, cell] of cells.entries()) {
    const row = Math.floor(position / 4);
    const headDirection = cell.rotation === 0 ? -1 : cell.rotation === 180 ? 1 : 0;
    assert.equal(row + headDirection / 2, 0.5);
  }
});

test("pages follow the folded strip around the slit from its lower right cover", () => {
  const cells = model.cells();
  let column = 3;
  let row = 1;
  assert.equal(cells[row * 4 + column].page, 1);
  const steps = [[0, -1], [-1, 0], [-1, 0], [-1, 0], [0, 1], [1, 0], [1, 0], [1, 0]];
  for (const [index, [dx, dy]] of steps.entries()) {
    column += dx;
    row += dy;
    assert.equal(cells[row * 4 + column].page, ((index + 1) % 8) + 1);
  }
});

test("an imported title can round-trip through a single-line input", () => {
  const book = blankBook();
  for (const separator of ["\n", "\r", "\u2028", "\u2029"]) {
    book.pages[0].title = "天" + separator + "空";
    assert.equal(model.valid(book), false);
  }
});
